"""Collect measured evidence and verify the local MVP handoff without retraining."""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
from xml.etree import ElementTree
from backend.artifacts import checkpoint_hash
from backend.app.nlp.engine import VERSION
from backend.app.nlp.engine import source_hashes


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


def main():
    manifest = read('artifacts/ner/training_manifest.json')
    metrics = read('artifacts/metrics.json')
    engine = read('artifacts/engine_manifest.json')
    version = manifest['model_version']
    checks = {}
    checks['frozen_model_integrity'] = checkpoint_hash(ROOT/'artifacts/ner/model-best') == manifest['checkpoint_sha256'] == metrics['checkpoint_sha256']
    checks['engine_model_rules_link'] = version == engine['model_version'] == metrics['model_version'] and metrics['rules_version'] == VERSION == engine['regex_version']
    split_hash = hashlib.sha256((ROOT/'artifacts/split_manifest.json').read_bytes()).hexdigest()
    checks['split_provenance'] = split_hash == manifest['split_manifest_sha256'] == metrics['split_manifest_sha256']
    checks['engine_source_provenance'] = metrics.get('engine_source_hashes') == source_hashes()
    evaluation_path = ROOT/'artifacts/evaluation_manifest.json'
    evaluation = read('artifacts/evaluation_manifest.json')
    original = read('artifacts/split_manifest.json')
    used = {uid for split in original['splits'].values() for uid in split['uids']}
    checks['fresh_holdout_disjoint_and_frozen'] = (not used.intersection(evaluation['uids'])
        and hashlib.sha256(evaluation_path.read_bytes()).hexdigest() == metrics['evaluation_manifest_sha256'])
    suites = list(ElementTree.parse(ROOT/'reports/backend-tests.xml').getroot().iter('testsuite'))
    counts = {'backend': sum(int(s.get('tests', 0)) for s in suites)}
    checks['backend_tests'] = bool(suites) and all(int(s.get('failures', 0)) == int(s.get('errors', 0)) == 0 for s in suites)
    unit = read('reports/frontend-unit.json')
    counts['frontend_unit'] = unit['numPassedTests']
    checks['frontend_unit_tests'] = unit['success'] and unit['numFailedTests'] == 0
    for filename, key in [('frontend-e2e.json', 'browser_e2e'), ('production-offline-e2e.json', 'production_offline_e2e')]:
        stats = read('reports/'+filename)['stats']
        counts[key] = stats['expected']
        checks[key] = stats['expected'] > 0 and stats['unexpected'] == stats['skipped'] == stats['flaky'] == 0
    parity = read('reports/cpu_gpu_parity.json')
    checks['cpu_gpu_parity'] = parity['status'] == 'passed' and parity['model_version'] == version
    offline = read('reports/offline_runtime_environment.json')
    checks['cpu_only_runtime_external_network_denied'] = (offline['status'] == 'passed' and offline['model_version'] == version
        and offline['backend'] == 'numpy' and not offline['cupy_installed'] and offline['external_network_denial_self_test'] == 'passed'
        and offline.get('rules_version') == VERSION)
    latency = read('reports/latency.json')
    checks['latency_target_measured'] = latency['model_version'] == version and latency['target_p95_below_2000ms_met']
    build = ROOT/'frontend/dist/index.html'
    checks['frontend_build_current'] = build.is_file() and all(path.stat().st_mtime <= build.stat().st_mtime for path in (ROOT/'frontend/src').rglob('*') if path.is_file())
    docs = ['docs/presentation_script.md', 'docs/defense_qa.md', 'docs/user_guide.md', 'docs/project_report.md', 'docs/handoff.md', 'docs/THIRD_PARTY_NOTICES.md']
    checks['handoff_documents_present'] = all((ROOT/path).is_file() and (ROOT/path).stat().st_size > 100 for path in docs)
    checks['model_last_and_training_history_present'] = (ROOT/'artifacts/ner/model-last/config.cfg').is_file() and (ROOT/'artifacts/ner/training_history.json').is_file()
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'accepted local MVP and handoff; P1 remains optional backlog',
              'status': 'passed' if all(checks.values()) else 'failed', 'model_version': version,
              'checks': checks, 'test_counts': counts, 'outstanding_mvp_items': [] if all(checks.values()) else [key for key, value in checks.items() if not value]}
    (ROOT/'reports/final_verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
