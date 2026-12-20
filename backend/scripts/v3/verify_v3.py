"""Final v3 verification (plan P8.4) -> reports/v3/final_verification.json.

Checks protocol order (holdout locked before any experiment), data integrity, promoted model
provenance, frozen holdout report freshness, policy source, and collected test/latency reports.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys


def load(relative):
    path = ROOT / relative
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def sha(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


def main():
    checks, notes = {}, {}
    holdout, split = load('artifacts/v3/holdout_manifest.json'), load('artifacts/v3/split_manifest.json')
    checks['holdout_locked_and_data_matches'] = bool(holdout and holdout['status'] == 'locked'
                                                    and (ROOT / holdout['path']).is_file() and sha(holdout['path']) == holdout['sha256_jsonl'])
    log = ROOT / 'artifacts/v3/experiments/runner.log'
    first_run = log.read_text(encoding='utf-8').splitlines()[0][:19] if log.is_file() else None
    locked = holdout['locked_at_utc'] if holdout else None
    if first_run and locked:
        # runner.log uses local time (UTC+7 on the training machine); compare in UTC.
        started = datetime.strptime(first_run, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp() - 7 * 3600
        checks['holdout_locked_before_experiments'] = datetime.fromisoformat(locked).timestamp() < started
    else:
        checks['holdout_locked_before_experiments'] = False
    checks['train_validation_disjoint_from_holdout'] = bool(split and holdout and
                                                            not set(split['splits']['validation']['uids']) & set(holdout['uids'])
                                                            and split['protocol']['disjoint_from_holdout_v3'])
    state = load('artifacts/v3/experiments/state.json') or {}
    checks['experiments_finished'] = bool(state.get('finished_at_utc'))
    notes['decisions'] = [{k: d[k] for k in ['component', 'kept', 'f1_gain', 'recall_change']} for d in state.get('decisions', [])]
    manifest = load('artifacts/ner/training_manifest.json') or {}
    checks['promoted_model_self_trained'] = (manifest.get('initialization') in {'from_scratch', 'self_pretrained'}
                                             and manifest.get('external_weights') is False)
    from backend.app.services.model_registry import ModelRegistry
    registry = ModelRegistry()
    registry.load()
    checks['registry_loads_promoted_model'] = registry.ready and registry.version == manifest.get('model_version')
    policy = load('reports/v3/policy_selection.json') or {}
    checks['policy_selected_on_validation_only'] = policy.get('data') == 'validation v3 only'
    gate = subprocess.run([sys.executable, str(ROOT / 'backend/scripts/v3/check_quality_gate.py')], capture_output=True, text=True, cwd=ROOT)
    report = load('reports/v3/final_report.json')
    checks['holdout_scored_once_and_report_current'] = bool(report) and gate.returncode == 0
    notes['quality_gate'] = gate.stdout.strip()
    tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider'], capture_output=True, text=True, cwd=ROOT)
    checks['backend_tests'] = tests.returncode == 0
    notes['backend_tests'] = tests.stdout.strip().splitlines()[-1] if tests.stdout.strip() else ''
    for name, relative in [('frontend_unit', 'reports/frontend-unit.json'), ('browser_e2e', 'reports/frontend-e2e.json')]:
        data = load(relative)
        stats = (data or {}).get('stats') or {}
        ok = bool(data) and (data.get('success') is True or (stats.get('unexpected', 1) == 0 and stats.get('expected', 0) > 0))
        checks[name] = ok
    latency = load('reports/v3/latency.json')
    checks['latency_within_budget'] = bool(latency) and latency.get('within_budget') is True
    status = 'passed' if all(checks.values()) else 'incomplete'
    out = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'status': status,
           'model_version': manifest.get('model_version'), 'checks': checks, 'notes': notes,
           'holdout': (report or {}).get('holdout', {}).get('engines', {}).get('hybrid_v3')}
    (ROOT / 'reports/v3').mkdir(parents=True, exist_ok=True)
    (ROOT / 'reports/v3/final_verification.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': status, 'checks': checks}, indent=1))
    return 0 if status == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
