"""CI quality gate (v4). Fails when the published evaluation no longer describes the shipped engine.

* reports/current/evaluation.json must match the current rules version, engine sources and models.
* On the English holdout v3, v4 (Cân bằng) must stay within 0.5 F1 points of the frozen v3 result,
  so the Vietnamese layer cannot silently degrade English.
* reports/v3/final_report.json stays as history; it is no longer required to match the engine.
"""
from _bootstrap import ROOT
import json
import sys

from backend.app.nlp import engine

TOLERANCE = 0.005


def main():
    problems = []
    current_path = ROOT / 'reports/current/evaluation.json'
    if not current_path.exists():
        print('quality gate FAILED: reports/current/evaluation.json is missing')
        return 1
    current = json.loads(current_path.read_text(encoding='utf-8'))
    manifest = json.loads((ROOT / 'artifacts/ner/training_manifest.json').read_text(encoding='utf-8'))
    e = current['engine']
    if e['rules_version'] != engine.VERSION:
        problems.append('report is for another rules version')
    if e['source_hashes'] != engine.source_hashes():
        problems.append('engine sources changed after the current report was written')
    if e['en_model_version'] != manifest['model_version']:
        problems.append('report is for another English model')
    vi_manifest = ROOT / 'artifacts/ner-vi/training_manifest.json'
    vi_version = json.loads(vi_manifest.read_text(encoding='utf-8'))['model_version'] if vi_manifest.exists() else None
    if e.get('vi_model_version') != vi_version:
        problems.append('report is for another Vietnamese model')
    en = next(d for d in current['datasets'] if d['id'] == 'en_holdout_v3')
    v3 = json.loads((ROOT / 'reports/v3/final_report.json').read_text(encoding='utf-8'))['holdout']['engines']['hybrid_v3']['f1']
    v4 = en['modes']['balanced']['micro']['f1']
    if v4 < v3 - TOLERANCE:
        problems.append(f'English holdout F1 {v4:.4f} fell more than {TOLERANCE} below v3 ({v3:.4f})')
    for p in problems:
        print('quality gate FAILED:', p)
    if not problems:
        summary = ', '.join(f"{d['id']}={d['modes']['balanced']['micro']['f1']:.4f}" for d in current['datasets'])
        print(f'quality gate passed: {summary} (v3 English reference {v3:.4f})')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
