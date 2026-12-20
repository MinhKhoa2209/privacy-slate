"""Freeze the promoted v3 system and score holdout v3 exactly once (plan P5.5).

  python backend/scripts/v3/evaluate_holdout.py [--e0 <run_dir>] [--ablation <run_dir> ...]

Writes artifacts/v3/freeze_manifest.json, reports/v3/final_report.json,
reports/v3/holdout_error_examples.json and artifacts/metrics.json (app evaluation page).
Refuses to run again once a report exists for a different frozen system.
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import json
import sys
from pathlib import Path

import spacy

import backend.v3.spacy_ext  # noqa: F401
from backend.artifacts import checkpoint_hash
from backend.app.nlp import engine
from backend.app.nlp.detectors import candidates_from_doc
from backend.app.nlp.policies import combine
from backend.app.nlp.span_resolver import resolve
from backend.v3.metrics import LABELS, evaluate, paired_bootstrap
from backend.v3.prepare import read_jsonl

FREEZE = ROOT / 'artifacts/v3/freeze_manifest.json'
REPORT = ROOT / 'reports/v3/final_report.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze_state():
    model = ROOT / 'artifacts/ner/model-best'
    manifest = json.loads((ROOT / 'artifacts/ner/training_manifest.json').read_text(encoding='utf-8'))
    assert manifest['checkpoint_sha256'] == checkpoint_hash(model), 'Promoted checkpoint does not match its manifest.'
    return {'model_version': manifest['model_version'], 'checkpoint_sha256': manifest['checkpoint_sha256'],
            'engine_source_hashes': engine.source_hashes(),
            'policy_selection_sha256': sha(ROOT / 'reports/v3/policy_selection.json'),
            'label_policy_sha256': sha(ROOT / 'configs/v3/label_policy.json'),
            'holdout_manifest_sha256': sha(ROOT / 'artifacts/v3/holdout_manifest.json')}


def predict(nlp, records):
    return [candidates_from_doc(doc) for doc in nlp.pipe((r['text'] for r in records), batch_size=64)]


def finalize(records, raw, fn):
    out = []
    for r, ner in zip(records, raw):
        spans, _ = resolve(r['text'], fn(r['text'], ner))
        out.append([(s.start, s.end, s.label) for s in spans])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--e0', help='run dir of the E0 (v2 recipe on v3 data) model used as baseline')
    p.add_argument('--ablation', nargs='*', default=[], help='seed-42 run dirs scored as ablation rows (NER-only)')
    args = p.parse_args()
    holdout_manifest = json.loads((ROOT / 'artifacts/v3/holdout_manifest.json').read_text(encoding='utf-8'))
    data = ROOT / holdout_manifest['path']
    if sha(data) != holdout_manifest['sha256_jsonl']:
        sys.exit('Holdout v3 data does not match its lock; run reserve_holdout.py --verify.')
    state = freeze_state()
    if REPORT.exists():
        old = json.loads(FREEZE.read_text(encoding='utf-8'))
        if {k: old.get(k) for k in state} != state:
            sys.exit('Holdout v3 was already scored for a different frozen system. Reserve holdout v4 first.')
    FREEZE.write_text(json.dumps({**state, 'frozen_at_utc': datetime.now(timezone.utc).isoformat()}, indent=2) + '\n',
                      encoding='utf-8')
    records = read_jsonl(data)
    spacy.require_cpu()
    final_nlp = spacy.load(ROOT / 'artifacts/ner/model-best')
    raw = predict(final_nlp, records)
    engines = {
        'regex_v2': [[(s.start, s.end, s.label) for s in resolve(r['text'], engine.prediction_candidates(r['text'], [], 'regex'))[0]] for r in records],
        'ner_v3': finalize(records, raw, lambda t, n: n),
        'hybrid_v3': finalize(records, raw, lambda t, n: engine.prediction_candidates(t, n, 'hybrid', 'balanced')),
        'hybrid_v3_recall': finalize(records, raw, lambda t, n: engine.prediction_candidates(t, n, 'hybrid', 'recall')),
        'hybrid_v3_precision': finalize(records, raw, lambda t, n: engine.prediction_candidates(t, n, 'hybrid', 'precision')),
    }
    v2_model = ROOT / 'artifacts/history/v2/model-best'
    if v2_model.exists():
        raw_v2 = predict(spacy.load(v2_model), records)
        engines['ner_v2_shipped'] = finalize(records, raw_v2, lambda t, n: n)
        engines['hybrid_v2_shipped'] = finalize(records, raw_v2, lambda t, n: combine(t, n, 'phone_context'))
    if args.e0:
        raw_e0 = predict(spacy.load(Path(args.e0) / 'model-best'), records)
        engines['ner_e0'] = finalize(records, raw_e0, lambda t, n: n)
        engines['hybrid_e0'] = finalize(records, raw_e0, lambda t, n: engine.prediction_candidates(t, n, 'hybrid', 'balanced'))
    results, counts, examples = {}, {}, []
    for name, preds in engines.items():
        res, c, ex = evaluate(records, preds, with_examples=True)
        results[name], counts[name] = res, c
        if name == 'hybrid_v3':
            examples = ex
        print(f"{name}: P={res['micro']['precision']:.4f} R={res['micro']['recall']:.4f} F1={res['micro']['f1']:.4f}", flush=True)
    paired = {f'hybrid_v3_vs_{b}': paired_bootstrap(counts[b], counts['hybrid_v3'])
              for b in ['hybrid_v2_shipped', 'hybrid_e0', 'ner_v3'] if b in counts}
    ablation = []
    for run in args.ablation:
        run = Path(run)
        res, _ = evaluate(records, finalize(records, predict(spacy.load(run / 'model-best'), records), lambda t, n: n))
        ablation.append({'run': run.relative_to(ROOT).as_posix() if run.is_absolute() else str(run), 'micro': res['micro'],
                         'ci95_f1': res['ci95']['micro']['f1']})
    engines_view = {name: {**r['micro'], 'ci95': r['ci95']['micro']} for name, r in results.items()}
    report = {'evaluated_at_utc': datetime.now(timezone.utc).isoformat(), 'freeze': state,
              'holdout': {'model_version': state['model_version'], 'documents': len(records), 'engines': engines_view,
                          'per_label': {name: {l: r[l] for l in LABELS} for name, r in results.items()},
                          'masking': {name: r['masking'] for name, r in results.items()}, 'paired': paired},
              'slices': results['hybrid_v3']['slices'], 'ablation_ner_only_seed42': ablation,
              'note': 'Scored once after freezing model, rules and post-processing on validation v3.'}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    (ROOT / 'reports/v3/holdout_error_examples.json').write_text(json.dumps(
        {'source': 'synthetic NVIDIA holdout v3; not user input', 'model_version': state['model_version'],
         'rules_version': engine.VERSION, 'examples': [{'mode': 'hybrid', **e} for e in examples]}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    # App evaluation page (v2-compatible shape).
    metrics = {'model_version': state['model_version'], 'checkpoint_sha256': state['checkpoint_sha256'],
               'rules_version': engine.VERSION, 'selected_policy': 'v3:' + '+'.join(engine.STEPS),
               'engine_source_hashes': state['engine_source_hashes'], 'split': 'holdout_v3', 'device': 'cpu',
               'evaluated_at_utc': report['evaluated_at_utc'],
               'split_manifest_path': 'artifacts/v3/split_manifest.json',
               'split_manifest_sha256': sha(ROOT / 'artifacts/v3/split_manifest.json'),
               'evaluation_manifest_path': 'artifacts/v3/holdout_manifest.json',
               'evaluation_manifest_sha256': state['holdout_manifest_sha256'],
               'model_selection': 'NER run and post-processing selected on validation v3; holdout v3 scored once after freeze',
               'results': {'regex': results['regex_v2'], 'ner': results['ner_v3'], 'hybrid': results['hybrid_v3']},
               'test_documents_over_api_text_limit': sum(len(r['text']) > 10000 for r in records)}
    if 'hybrid_v2_shipped' in results:
        metrics['legacy_hybrid_on_same_holdout'] = results['hybrid_v2_shipped']
    (ROOT / 'artifacts/metrics.json').write_text(json.dumps(metrics, indent=2) + '\n', encoding='utf-8')
    (ROOT / 'artifacts/error_examples.json').write_text(json.dumps(
        {'source': 'synthetic NVIDIA holdout v3; not user input', 'model_version': state['model_version'],
         'rules_version': engine.VERSION, 'examples': [{'mode': 'hybrid', **e} for e in examples]}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('report:', REPORT.relative_to(ROOT).as_posix())


if __name__ == '__main__':
    main()
