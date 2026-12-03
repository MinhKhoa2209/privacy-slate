"""Predeclared validation ablation; freeze policy before fresh-holdout scoring."""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import spacy
from backend.artifacts import checkpoint_hash
from backend.benchmark import evaluate_predictions
from backend.app.nlp.detectors import candidates_from_doc
from backend.app.nlp.policies import POLICIES, combine
from backend.app.nlp.span_resolver import resolve


def main():
    model = ROOT/'artifacts/ner/model-best'
    manifest = json.loads((model.parent/'training_manifest.json').read_text(encoding='utf-8'))
    assert checkpoint_hash(model) == manifest['checkpoint_sha256']
    source = ROOT/'data/benchmark/validation.jsonl'
    records = [json.loads(line) for line in source.read_text(encoding='utf-8').splitlines()]
    spacy.require_cpu(); nlp = spacy.load(model)
    ner = [candidates_from_doc(doc) for doc in nlp.pipe((row['text'] for row in records), batch_size=16)]
    results = {}
    for policy in POLICIES:
        predictions = []
        for row, raw in zip(records, ner, strict=True):
            spans, _ = resolve(row['text'], combine(row['text'], raw, policy))
            predictions.append([(e.start,e.end,e.label) for e in spans])
        results[policy], _ = evaluate_predictions(records, predictions)
        print(policy, results[policy]['micro'], flush=True)
    selected = max(POLICIES, key=lambda policy: (results[policy]['micro']['f1'] or 0, results[policy]['micro']['precision'] or 0))
    report = {'selected_at_utc': datetime.now(timezone.utc).isoformat(), 'model_version': manifest['model_version'],
              'source': 'original validation split only', 'validation_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'candidate_policies': list(POLICIES), 'selection': 'maximum exact micro F1, then precision',
              'selected_policy': selected, 'results': results, 'test_used_for_selection': False,
              'motivation': 'Legacy test errors motivated hypotheses; independent fresh holdout required after validation selection.'}
    (ROOT/'reports/policy_selection.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('SELECTED:',selected,flush=True)


if __name__ == '__main__': main()
