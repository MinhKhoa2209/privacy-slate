"""CI quality gate: the published evaluation must describe the shipped engine and must not regress.

* reports/current/evaluation.json matches the rules version, engine sources, model and dataset manifests.
* On holdout v3, Balanced stays within 0.5 F1 points of the frozen v3 result for PERSON, EMAIL and PHONE.
"""
from _bootstrap import ROOT
import hashlib
import json
import sys

from backend.app.nlp import engine

TOLERANCE = 0.005


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def main():
    current, manifest = load('reports/current/evaluation.json'), load('artifacts/ner/training_manifest.json')
    e, problems = current['engine'], []
    if e['rules_version'] != engine.VERSION:
        problems.append('report is for another rules version')
    if e['source_hashes'] != engine.source_hashes():
        problems.append('engine sources changed after the report was written')
    if e['en_model_version'] != manifest['model_version']:
        problems.append('report is for another model')
    for d in current['datasets']:
        if hashlib.sha256((ROOT / d['manifest_path']).read_bytes()).hexdigest() != d['manifest_sha256']:
            problems.append(f'dataset manifest changed: {d["id"]}')
    reference = load('reports/v3/final_report.json')['holdout']['engines']['hybrid_v3']['f1']
    score = next(d for d in current['datasets'] if d['id'] == 'en_holdout_v3')['modes']['balanced']['micro']['f1']
    if score < reference - TOLERANCE:
        problems.append(f'holdout v3 F1 {score:.4f} fell more than {TOLERANCE} below v3 ({reference:.4f})')
    for p in problems:
        print('quality gate FAILED:', p)
    if not problems:
        print('quality gate passed:', ', '.join(f"{d['id']}={d['modes']['balanced']['micro']['f1']:.4f}" for d in current['datasets']))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
