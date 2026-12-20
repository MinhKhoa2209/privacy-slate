"""Protocol checks for the locked holdout v3. Data files are git-ignored, so data checks are skipped
when the cohort has not been restored (python backend/scripts/v3/reserve_holdout.py --verify)."""
import hashlib
import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'artifacts/v3/holdout_manifest.json'
pytestmark = pytest.mark.skipif(not MANIFEST.exists(), reason='holdout v3 not reserved yet')


def manifest():
    return json.loads(MANIFEST.read_text(encoding='utf-8'))


def test_manifest_is_locked_and_complete():
    m = manifest()
    assert m['status'] == 'locked' and m['locked_at_utc']
    assert len(m['uids']) == len(set(m['uids'])) == m['target_documents'] == m['summary']['documents']


def test_disjoint_from_every_previously_used_split():
    uids = set(manifest()['uids'])
    split = json.loads((ROOT / 'artifacts/split_manifest.json').read_text(encoding='utf-8'))
    for name, info in split['splits'].items():
        assert uids.isdisjoint(info['uids']), name
    v2 = json.loads((ROOT / 'artifacts/evaluation_manifest.json').read_text(encoding='utf-8'))
    assert uids.isdisjoint(v2['uids'])


def test_label_policy_unchanged_since_lock():
    m = manifest()
    path = ROOT / m['label_policy']['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == m['label_policy']['sha256']


def test_data_file_matches_lock_when_present():
    m = manifest()
    path = ROOT / m['path']
    if not path.exists():
        pytest.skip('holdout data not restored locally')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == m['sha256_jsonl']
    rows = [json.loads(line) for line in path.open(encoding='utf-8')]
    assert [r['uid'] for r in rows] == m['uids']
    assert len({r['group_id'] for r in rows}) == len(rows)


def test_one_document_per_uid_and_both_locales_present():
    m = manifest()
    assert len(set(m['uids'])) == len(m['uids'])
    assert set(m['summary']['by_locale']) == {'us', 'intl'}
