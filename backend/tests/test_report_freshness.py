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


def test_v3_training_summary_is_filled_from_split_and_source_run(tmp_path, monkeypatch):
    import backend.app.main as module
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    split = tmp_path/'artifacts/v3/split_manifest.json'
    split.parent.mkdir(parents=True)
    split.write_text(json.dumps({'splits': {'train': {'documents': 93248}, 'validation': {'documents': 3000}}}))
    run = tmp_path/'artifacts/v3/runs/E6/x/seed43'
    run.mkdir(parents=True)
    (run/'result.json').write_text(json.dumps({'train_seconds': 2584}))
    model = tmp_path/'artifacts/ner/model-best'
    model.mkdir(parents=True)
    (model.parent/'training_manifest.json').write_text(json.dumps({
        'model_version': 'known', 'seed': 43, 'backend': 'cupy', 'validation': {'f1': 0.9858},
        'source_run': 'artifacts/v3/runs/E6/x/seed43'}))
    (tmp_path/'artifacts/metrics.json').write_text(json.dumps({
        'model_version': 'known', 'rules_version': VERSION, 'split_manifest_path': 'artifacts/v3/split_manifest.json',
        'split_manifest_sha256': hashlib.sha256(split.read_bytes()).hexdigest()}))
    registry = SimpleNamespace(ready=True, version='known', failure=None, load=lambda: None, path=model)
    with TestClient(create_app(registry)) as client:
        training = client.get('/api/v1/evaluation').json()['training']
    assert training['train_documents'] == 93248
    assert training['validation_documents'] == 3000
    assert training['validation_best_f1'] == 0.9858
    assert training['elapsed_seconds'] == 2584
    assert training['history'] == []
