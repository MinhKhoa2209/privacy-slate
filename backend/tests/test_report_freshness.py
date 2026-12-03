import hashlib
import json
from types import SimpleNamespace
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.nlp.engine import VERSION


def test_evaluation_requires_matching_model_rules_and_split(tmp_path, monkeypatch):
    import backend.app.main as module
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    directory = tmp_path/'artifacts'
    directory.mkdir()
    split = directory/'split_manifest.json'
    split.write_text('{"seed":42}')
    metrics = {'model_version': 'known', 'rules_version': VERSION,
               'split_manifest_sha256': hashlib.sha256(split.read_bytes()).hexdigest()}
    path = directory/'metrics.json'
    path.write_text(json.dumps(metrics))
    registry = SimpleNamespace(ready=True, version='known', failure=None, load=lambda: None)
    with TestClient(create_app(registry)) as client:
        assert client.get('/api/v1/evaluation').json()['status'] == 'evaluated'
        metrics['rules_version'] = 'outdated-rule'
        path.write_text(json.dumps(metrics))
        assert client.get('/api/v1/evaluation').json()['status'] == 'stale_checkpoint'
        metrics['rules_version'] = VERSION
        path.write_text(json.dumps(metrics))
        split.write_text('{"seed":43}')
        assert client.get('/api/v1/evaluation').json()['status'] == 'stale_checkpoint'
