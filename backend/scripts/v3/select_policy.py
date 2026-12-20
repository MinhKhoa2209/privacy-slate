"""Select the v3 hybrid post-processing pipeline on validation v3 only (plan P4.6).

Input: one or more val_predictions.json files (raw NER predictions of the frozen model or of
ensemble members). Greedy forward selection over post-processing steps under
configs/v3/selection_rule.json; output reports/v3/policy_selection.json.
"""
from _bootstrap import ROOT
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from backend.app.nlp.entities import Candidate
from backend.app.nlp.policies import combine
from backend.app.nlp.postprocess import STEPS, apply
from backend.app.nlp.span_resolver import resolve
from backend.v3.metrics import evaluate, paired_bootstrap
from backend.v3.prepare import read_jsonl

RULE = json.loads((ROOT / 'configs/v3/selection_rule.json').read_text(encoding='utf-8'))


def vote(prediction_sets, k):
    out = []
    for doc_preds in zip(*prediction_sets):
        c = Counter(tuple(p) for preds in doc_preds for p in preds)
        out.append(sorted(span for span, n in c.items() if n >= k))
    return out


def run_pipeline(records, raw, steps, base='email_guard'):
    out = []
    for r, preds in zip(records, raw):
        text = r['text']
        ner = [Candidate(a, b, l, ('ner:self-trained',)) for a, b, l in preds]
        found = apply(text, list(ner) if base == 'ner' else combine(text, ner, 'email_guard'), steps)
        spans, _ = resolve(text, found)
        out.append([(s.start, s.end, s.label) for s in spans])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('predictions', nargs='+')
    p.add_argument('--vote-k', type=int, default=0, help='ensemble threshold; default = majority')
    p.add_argument('--output', default=str(ROOT / 'reports/v3/policy_selection.json'))
    args = p.parse_args()
    records = read_jsonl(ROOT / 'data/benchmark/v3/validation.jsonl')
    sets = [json.loads(Path(x).read_text(encoding='utf-8')) for x in args.predictions]
    k = args.vote_k or (len(sets) // 2 + 1)
    raw = sets[0] if len(sets) == 1 else vote(sets, k)
    ner_only, ner_counts = evaluate(records, raw, bootstrap_n=200)
    gain_min = RULE['keep_component_if']['mean_f1_gain_at_least']
    drop_max = RULE['keep_component_if']['mean_recall_drop_at_most']
    history, candidates = [], []
    for base in ['ner', 'email_guard']:  # both starting points are scored on validation
        chosen = []
        best_res, best_counts = evaluate(records, run_pipeline(records, raw, chosen, base), bootstrap_n=200)
        history.append({'base': base, 'steps': [], 'micro': best_res['micro']})
        while True:
            trials = []
            for step in sorted(set(STEPS) - set(chosen)):
                if step.startswith('phone_rules') and any(c.startswith('phone_rules') for c in chosen):
                    continue
                res, counts = evaluate(records, run_pipeline(records, raw, chosen + [step], base), bootstrap_n=200)
                history.append({'base': base, 'steps': chosen + [step], 'micro': res['micro']})
                gain = res['micro']['f1'] - best_res['micro']['f1']
                drop = best_res['micro']['recall'] - res['micro']['recall']
                if gain >= gain_min and drop <= drop_max:
                    trials.append((gain, step, res, counts))
            if not trials:
                break
            gain, step, best_res, best_counts = max(trials, key=lambda t: t[0])
            chosen.append(step)
            print(f'[{base}] + {step}: F1={best_res["micro"]["f1"]:.4f} R={best_res["micro"]["recall"]:.4f}', flush=True)
        candidates.append((best_res['micro']['f1'], base == 'ner', base, chosen))
        print(f'[{base}] F1={best_res["micro"]["f1"]:.4f} steps={chosen}', flush=True)
    _, _, base, chosen = max(candidates)  # tie -> simpler raw-NER base
    final, final_counts = evaluate(records, run_pipeline(records, raw, chosen, base))
    report = {'selected_at_utc': datetime.now(timezone.utc).isoformat(), 'data': 'validation v3 only',
              'predictions': [{'path': Path(x).as_posix(), 'sha256': hashlib.sha256(Path(x).read_bytes()).hexdigest()}
                              for x in args.predictions],
              'ensemble_vote_k': k if len(sets) > 1 else None, 'base': base,
              'base_options': {'ner': 'raw NER predictions', 'email_guard': 'guarded NER + regex EMAIL'},
              'method': 'for each base, greedy forward selection under configs/v3/selection_rule.json; best validation F1 wins (tie -> raw NER)',
              'selected_steps': chosen, 'ner_only': ner_only['micro'], 'selected': final,
              'selected_vs_ner_only': paired_bootstrap(ner_counts, final_counts), 'history': history}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    m = final['micro']
    print('selected', base, chosen, f"P={m['precision']:.4f} R={m['recall']:.4f} F1={m['f1']:.4f}")


if __name__ == '__main__':
    main()
