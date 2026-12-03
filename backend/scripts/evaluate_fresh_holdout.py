"""Freeze a new evaluation cohort excluding all previously used benchmark IDs/groups.

Policy must already be selected on validation. Never select policy in this script.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import spacy
from backend.app.nlp.detectors import candidates_from_doc
from backend.app.nlp.engine import POLICY, VERSION, prediction_candidates, source_hashes
from backend.app.nlp.policies import combine
from backend.app.nlp.span_resolver import resolve
from backend.app.nlp.pseudonymizer import annotate, render
from backend.artifacts import checkpoint_hash
from backend.benchmark import evaluate_predictions


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    selection = json.loads((ROOT/'reports/policy_selection.json').read_text(encoding='utf-8'))
    assert selection['selected_policy'] == POLICY and not selection['test_used_for_selection']
    frozen_path = ROOT/'artifacts/evaluation_manifest.json'
    if frozen_path.exists():
        frozen = json.loads(frozen_path.read_text(encoding='utf-8'))
        if (frozen['engine_source_hashes_before_scoring'] != source_hashes()
                or frozen['policy_selection_sha256'] != digest(ROOT/'reports/policy_selection.json')):
            raise ValueError('This holdout has already been scored for another frozen policy. Reserve a new cohort before further optimization.')
    manifest = json.loads((ROOT/'artifacts/ner/training_manifest.json').read_text(encoding='utf-8'))
    assert selection['model_version'] == manifest['model_version'], 'Reselect policy on validation for this checkpoint.'
    assert checkpoint_hash(ROOT/'artifacts/ner/model-best') == manifest['checkpoint_sha256']
    history = ROOT/'artifacts/history/v1'
    history.mkdir(parents=True, exist_ok=True)
    for name in ['metrics.json', 'error_examples.json']:
        old = ROOT/'artifacts'/name
        if old.exists() and not (history/name).exists(): (history/name).write_bytes(old.read_bytes())
    used_uids, used_groups = set(), set()
    for split in ['train', 'validation', 'test']:
        for line in (ROOT/f'data/benchmark/{split}.jsonl').open(encoding='utf-8'):
            row = json.loads(line); used_uids.add(row['uid']); used_groups.add(row['group_id'])
    candidates = []
    for line in (ROOT/'data/processed/nemotron-pii/test.jsonl').open(encoding='utf-8'):
        row = json.loads(line)
        if row['uid'] not in used_uids and row['group_id'] not in used_groups:
            rank = hashlib.sha256(f'fresh-20261203:{row["uid"]}'.encode()).hexdigest()
            candidates.append((rank, row))
    spacy.require_cpu(); nlp = spacy.load(ROOT/'artifacts/ner/model-best')
    records, skipped = [], 0
    for _, row in sorted(candidates, key=lambda item:item[0]):
        doc = nlp.make_doc(row['text'])
        if any(doc.char_span(e['start'], e['end'], label=e['label'], alignment_mode='strict') is None for e in row['entities']):
            skipped += 1; continue
        records.append(row)
        if len(records) == 1000: break
    assert len(records) == 1000
    cohort = ROOT/'data/benchmark/holdout-v2.jsonl'
    cohort.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in records),encoding='utf-8')
    evaluation = {'name': 'fresh_holdout_v2', 'seed': 'fresh-20261203', 'documents': len(records),
                  'uids': [row['uid'] for row in records], 'sha256_jsonl': digest(cohort),
                  'excluded': 'all original train/validation/test UID and normalized-text group IDs',
                  'original_split_manifest_sha256': digest(ROOT/'artifacts/split_manifest.json'),
                  'strict_alignment_exclusions_in_prefix': skipped, 'policy_selection_sha256': digest(ROOT/'reports/policy_selection.json'),
                  'engine_source_hashes_before_scoring': source_hashes()}
    eval_path = ROOT/'artifacts/evaluation_manifest.json'
    eval_path.write_text(json.dumps(evaluation,indent=2),encoding='utf-8')
    predictions = {mode: [] for mode in ['regex','ner','hybrid','legacy_hybrid']}
    for row, doc in zip(records,nlp.pipe((row['text'] for row in records),batch_size=16),strict=True):
        raw = candidates_from_doc(doc)
        for mode in predictions:
            found = combine(row['text'],raw,'legacy') if mode=='legacy_hybrid' else prediction_candidates(row['text'],raw,mode)
            spans,_=resolve(row['text'],found)
            metadata = annotate(row['text'], spans)
            rendered = render(row['text'], spans, [span['id'] for span in metadata])
            expected = row['text']
            for entity in reversed(metadata):
                expected = expected[:entity['start']]+entity['placeholder']+expected[entity['end']:]
            assert rendered['masked_text'] == expected
            predictions[mode].append([(e.start,e.end,e.label) for e in spans])
    results, errors = {}, []
    for mode,predicted in predictions.items():
        results[mode], examples = evaluate_predictions(records,predicted)
        results[mode]['renderer_documents_verified'] = len(records)
        errors.extend({'mode':mode,**item} for item in examples)
        print(mode,results[mode]['micro'],flush=True)
    metrics={'model_version':manifest['model_version'],'checkpoint_sha256':manifest['checkpoint_sha256'],
             'rules_version':VERSION,'selected_policy':POLICY,'engine_source_hashes':source_hashes(),
             'split':'fresh_holdout_v2','device':'cpu','evaluated_at_utc':datetime.now(timezone.utc).isoformat(),
             'split_manifest_sha256':manifest['split_manifest_sha256'],'evaluation_manifest_sha256':digest(eval_path),
             'test_jsonl_sha256':digest(cohort),'model_selection':'NER checkpoint selected on validation; hybrid policy selected on validation; fresh holdout scored after freeze',
             'legacy_hybrid_on_same_holdout':results.pop('legacy_hybrid'),'results':results,
             'test_documents_over_api_text_limit':sum(len(row['text'])>10000 for row in records)}
    (ROOT/'artifacts/metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    (ROOT/'artifacts/error_examples.json').write_text(json.dumps({'source':'synthetic NVIDIA fresh holdout; not user input','model_version':manifest['model_version'],'rules_version':VERSION,'examples':errors},indent=2,ensure_ascii=False),encoding='utf-8')
    assert evaluation['engine_source_hashes_before_scoring']==source_hashes()


if __name__ == '__main__': main()
