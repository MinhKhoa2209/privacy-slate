import json
from types import SimpleNamespace
from backend.app.nlp.engine import SERVED
from backend.app.services.model_registry import ModelRegistry
from backend.artifacts import checkpoint_hash


def test_smoke_and_changed_checkpoints_cannot_be_loaded(tmp_path, monkeypatch):
    import spacy
    model = tmp_path/'model-best'
    model.mkdir()
    (model/'weights').write_bytes(b'checkpoint')
    fake = SimpleNamespace(pipe_names=['ner'], get_pipe=lambda name: SimpleNamespace(labels=SERVED))
    monkeypatch.setattr(spacy, 'load', lambda path: fake)
    monkeypatch.setattr(spacy, 'require_cpu', lambda: None)
    manifest = {'initialization': 'from_scratch', 'purpose': 'environment_smoke',
                'model_version': 'test-version', 'checkpoint_sha256': checkpoint_hash(model)}
    path = tmp_path/'training_manifest.json'
    path.write_text(json.dumps(manifest))
    registry = ModelRegistry(model)
    registry.load()
    assert not registry.ready
    assert registry.failure == 'CHECKPOINT_MANIFEST_INVALID'
    manifest['purpose'] = 'project_training'
    path.write_text(json.dumps(manifest))
    registry.load()
    assert registry.ready
    (model/'weights').write_bytes(b'changed')
    other = ModelRegistry(model)
    other.load()
    assert not other.ready
    # Reusing a registry must not keep a previously loaded model after failure.
    registry.load()
    assert not registry.ready
    assert registry.version is None


def test_relative_model_env_path_is_project_relative(tmp_path, monkeypatch):
    import backend.app.services.model_registry as module
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    monkeypatch.setenv('PRIVACY_SLATE_MODEL_PATH', 'artifacts/ner/model-best')
    assert ModelRegistry().path == (tmp_path/'artifacts/ner/model-best').resolve()
