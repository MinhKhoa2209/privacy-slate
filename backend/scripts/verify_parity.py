"""Compare one frozen checkpoint on CPU/GPU; no training or test-set tuning."""
from _bootstrap import ROOT
from datetime import datetime, timezone
import gc
import hashlib
import json
import spacy
from backend.artifacts import checkpoint_hash


def main():
    model = ROOT/'artifacts/ner/model-best'
    manifest = json.loads((model.parent/'training_manifest.json').read_text(encoding='utf-8'))
    checksum = checkpoint_hash(model)
    if checksum != manifest['checkpoint_sha256']:
        raise ValueError('Checkpoint checksum mismatch.')
    split_path = ROOT/'artifacts/split_manifest.json'
    split = json.loads(split_path.read_text(encoding='utf-8'))
    validation_path = ROOT/'data/benchmark/validation.jsonl'
    if hashlib.sha256(validation_path.read_bytes()).hexdigest() != split['splits']['validation']['sha256_jsonl']:
        raise ValueError('Validation checksum mismatch.')
    rows = [json.loads(line) for line in validation_path.read_text(encoding='utf-8').splitlines()]
    demo = json.loads((ROOT/'data/demo/examples.json').read_text(encoding='utf-8'))
    records = [(row['uid'], row['text']) for row in rows] + [(f'demo:{row["id"]}', row['text']) for row in demo]
    outputs, backends = {}, {}
    for device in ['cpu', 'gpu']:
        spacy.require_cpu() if device == 'cpu' else spacy.require_gpu(0)
        nlp = spacy.load(model)
        backends[device] = nlp.get_pipe('ner').model.ops.name
        outputs[device] = [[(e.start_char, e.end_char, e.label_) for e in doc.ents]
                           for doc in nlp.pipe((text for _, text in records), batch_size=16)]
        print(f'{device}: {len(outputs[device])} documents; backend={backends[device]}', flush=True)
        del nlp
        gc.collect()
    differences = [uid for (uid, _), cpu, gpu in zip(records, outputs['cpu'], outputs['gpu'], strict=True) if cpu != gpu]
    assert checkpoint_hash(model) == checksum, 'Parity check modified checkpoint.'
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'status': 'passed' if not differences else 'differences_observed',
              'model_version': manifest['model_version'], 'checkpoint_sha256': checksum,
              'scope': '1000 frozen validation documents plus synthetic demo cases; test not used',
              'documents': len(records), 'exact_prediction_matches': len(records)-len(differences),
              'exact_prediction_match_rate': (len(records)-len(differences))/len(records),
              'comparison': 'exact ordered (start, end, label) lists',
              'backends': backends, 'mismatched_uids': differences,
              'note': 'Measured parity on this hardware/runtime, not a guarantee of bit-identical floats on every device.'}
    (ROOT/'reports/cpu_gpu_parity.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
