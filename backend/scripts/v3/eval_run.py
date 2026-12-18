"""Score one trained run on validation v3 (NER-only predictions, primary labels).
Writes result.json, val_predictions.json and val_counts.npy next to the model."""
from _bootstrap import ROOT
import json
import sys
import time
from pathlib import Path

import numpy as np
import spacy

import backend.v3.spacy_ext  # noqa: F401  (registers the custom scorer/readers used in configs)
from backend.v3.metrics import LABELS, evaluate
from backend.v3.prepare import read_jsonl


def main(run_dir):
    run = Path(run_dir)
    spacy.prefer_gpu()
    nlp = spacy.load(run / 'model-best')
    records = read_jsonl(ROOT / 'data/benchmark/v3/validation.jsonl')
    started = time.perf_counter()
    predictions = [[(e.start_char, e.end_char, e.label_) for e in doc.ents if e.label_ in LABELS]
                   for doc in nlp.pipe((r['text'] for r in records), batch_size=64)]
    seconds = time.perf_counter() - started
    result, counts = evaluate(records, predictions)
    meta = json.loads((run / 'model-best' / 'meta.json').read_text(encoding='utf-8'))
    result['training_scores'] = meta.get('performance', {})
    result['inference_seconds_validation'] = round(seconds, 2)
    result['labels_in_model'] = sorted(nlp.get_pipe('ner').labels)
    (run / 'val_predictions.json').write_text(json.dumps(predictions), encoding='utf-8')
    np.save(run / 'val_counts.npy', counts)
    (run / 'result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    m = result['micro']
    f = lambda x: 'n/a' if x is None else f'{x:.4f}'
    print(f"{run.name}: P={f(m['precision'])} R={f(m['recall'])} F1={f(m['f1'])}", flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
