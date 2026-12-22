import pytest
import backend.app.main as app_module
import backend.app.evaluation_report as report_module
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.services.model_registry import ModelRegistry


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Tests must not depend on whether someone has trained/evaluated locally.
    demo = tmp_path/'data/demo'
    demo.mkdir(parents=True)
    (demo/'examples.json').write_bytes((app_module.ROOT/'data/demo/examples.json').read_bytes())
    monkeypatch.setattr(app_module, 'ROOT', tmp_path)
    monkeypatch.setattr(report_module, 'ROOT', tmp_path)
    with TestClient(create_app(ModelRegistry(tmp_path/'absent', tmp_path/'absent-vi'))) as connection:
        yield connection


def render_body(text, analyzed, selected=None):
    return {'text': text, 'document_hash': analyzed['document_hash'],
            'spans': [{key: span[key] for key in ['id', 'start', 'end', 'label']} for span in analyzed['spans']],
            'selected_ids': selected if selected is not None else [span['id'] for span in analyzed['spans']]}
