"""CI quality gate for v3 (plan P8.3). Passes trivially before the v3 holdout report exists.

Once reports/v3/final_report.json exists it must still describe the shipped system (model,
engine sources, policy) and hybrid v3 must not be worse than the shipped v2 hybrid on holdout v3.
"""
from _bootstrap import ROOT
import json
import sys

from backend.app.nlp import engine


def main():
    path = ROOT / 'reports/v3/final_report.json'
    if not path.exists():
        print('quality gate: no v3 holdout report yet (validation stage) - skipped')
        return 0
    report = json.loads(path.read_text(encoding='utf-8'))
    manifest = json.loads((ROOT / 'artifacts/ner/training_manifest.json').read_text(encoding='utf-8'))
    problems = []
    if report['freeze']['model_version'] != manifest['model_version']:
        problems.append('final report is for a different model')
    if report['freeze']['engine_source_hashes'] != engine.source_hashes():
        problems.append('engine/rules changed after the holdout was scored (stale report)')
    engines = report['holdout']['engines']
    if 'hybrid_v2_shipped' in engines and engines['hybrid_v3']['f1'] < engines['hybrid_v2_shipped']['f1']:
        problems.append('hybrid v3 F1 is below the shipped v2 hybrid on holdout v3')
    for p in problems:
        print('quality gate FAILED:', p)
    if not problems:
        print(f"quality gate passed: hybrid v3 F1={engines['hybrid_v3']['f1']:.4f}")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
