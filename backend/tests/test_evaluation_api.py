import hashlib
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

import backend.app.evaluation_report as report_module
from backend.app.main import create_app
from backend.app.nlp import engine


def test_no_report_shows_no_numbers(client, tmp_path, monkeypatch):
    monkeypatch.setattr(report_module, 'ROOT', tmp_path)
    result = client.get('/api/v1/evaluation').json()
    assert result['status'] == 'missing'
    assert result['report'] is None and result['training'] is None and result['history'] is None


def _write_report(root, **engine_fields):
    manifest = root / 'data/eval/vi_test_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text('{"documents": 2}')
    report = {'evaluated_at_utc': '2026-12-22T00:00:00+00:00',
              'engine': {'rules_version': engine.VERSION, 'source_hashes': engine.source_hashes(),
                         'en_model_version': 'known', 'vi_model_version': None, **engine_fields},
              'datasets': [{'id': 'vi_test_v1', 'manifest_path': 'data/eval/vi_test_manifest.json',
                            'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}]}
    path = root / 'reports/current/evaluation.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report))
    return path, manifest


def test_report_is_current_only_when_engine_models_and_datasets_match(tmp_path, monkeypatch):
    monkeypatch.setattr(report_module, 'ROOT', tmp_path)
    registry = SimpleNamespace(ready=True, version='known', vi_version=None, failure=None, load=lambda: None)
    path, manifest = _write_report(tmp_path)
    with TestClient(create_app(registry)) as client:
        result = client.get('/api/v1/evaluation').json()
        assert result['status'] == 'current' and result['report']['datasets'][0]['id'] == 'vi_test_v1'
        manifest.write_text('{"documents": 3}')
        result = client.get('/api/v1/evaluation').json()
        assert result['status'] == 'stale' and result['report'] is None and result['checks']['datasets'] is False
    _write_report(tmp_path, en_model_version='other')
    with TestClient(create_app(registry)) as client:
        result = client.get('/api/v1/evaluation').json()
        assert result['status'] == 'stale' and result['checks']['en_model'] is False
        assert result['stale_report_date'] == '2026-12-22T00:00:00+00:00'
    _write_report(tmp_path, rules_version='old-rules')
    with TestClient(create_app(registry)) as client:
        assert client.get('/api/v1/evaluation').json()['checks']['rules_version'] is False


def test_training_summary_comes_from_split_and_source_run(tmp_path, monkeypatch):
    monkeypatch.setattr(report_module, 'ROOT', tmp_path)
    split = tmp_path / 'artifacts/v3/split_manifest.json'
    split.parent.mkdir(parents=True)
    split.write_text(json.dumps({'splits': {'train': {'documents': 93248}, 'validation': {'documents': 3000}}}))
    run = tmp_path / 'artifacts/v3/runs/E6/x/seed43'
    run.mkdir(parents=True)
    (run / 'result.json').write_text(json.dumps({'train_seconds': 2584}))
    model = tmp_path / 'artifacts/ner/model-best'
    model.mkdir(parents=True)
    (model.parent / 'training_manifest.json').write_text(json.dumps({
        'model_version': 'known', 'seed': 43, 'validation': {'f1': 0.9858}, 'source_run': 'artifacts/v3/runs/E6/x/seed43'}))
    registry = SimpleNamespace(ready=True, version='known', vi_version=None, failure=None, load=lambda: None, path=model)
    with TestClient(create_app(registry)) as client:
        training = client.get('/api/v1/evaluation').json()['training']
    assert training == {'model_version': 'known', 'seed': 43, 'train_documents': 93248, 'validation_documents': 3000,
                        'validation_f1': 0.9858, 'train_seconds': 2584, 'max_steps': None}
