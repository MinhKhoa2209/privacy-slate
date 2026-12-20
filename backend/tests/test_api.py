from threading import Lock
from types import SimpleNamespace
import json
import pytest
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.nlp.entities import entity_id, document_hash
from conftest import render_body


def test_no_checkpoint_is_explicit_503_and_regex_is_opt_in(client):
    health = client.get('/api/v1/health')
    assert health.status_code == 503
    assert health.json()['ready'] is False
    assert client.post('/api/v1/analyze', json={'text': 'Alice'}).status_code == 503
    response = client.post('/api/v1/analyze', json={'text': 'Alice at a@example.com', 'mode': 'regex'})
    assert response.status_code == 200
    assert [s['label'] for s in response.json()['spans']] == ['EMAIL']
    assert 'REGEX_DIAGNOSTIC_ONLY_PERSON_NOT_ANALYZED' in response.json()['warnings']


def test_real_regex_analyze_render_roundtrip(client):
    text = '😀 Email a@example.com\r\nCall +1 202-555-0147.  '
    analyzed = client.post('/api/v1/analyze', json={'text': text, 'mode': 'regex'}).json()
    response = client.post('/api/v1/render', json=render_body(text, analyzed))
    assert response.status_code == 200
    assert response.json()['masked_text'] == '😀 Email [EMAIL_1]\r\nCall [PHONE_1].  '
    assert response.headers['cache-control'] == 'no-store'
    changed = render_body(text+'extra', analyzed)
    assert client.post('/api/v1/render', json=changed).status_code == 409


def test_invalid_selection_and_boundaries(client):
    text = 'a@example.com'
    analyzed = client.post('/api/v1/analyze', json={'text': text, 'mode': 'regex'}).json()
    body = render_body(text, analyzed, ['x'*20])
    assert client.post('/api/v1/render', json=body).status_code == 422
    body = render_body(text, analyzed)
    body['spans'][0]['end'] = 100
    assert client.post('/api/v1/render', json=body).status_code == 422
    body = render_body(text, analyzed)
    body['spans'].append(body['spans'][0])
    assert client.post('/api/v1/render', json=body).status_code == 422
    body = render_body(text, analyzed)
    body['spans'][0]['id'] = '0'*20
    assert client.post('/api/v1/render', json=body).status_code == 422


@pytest.mark.parametrize('body', [{'text': ' '}, {'text': 'a'*10001}, {'text': 123}, {'text': '\ud800'},
                                  {'text': 'safe', 'secret@example.com': 'secret@example.com'}])
def test_validation_has_no_raw_input_echo(client, body):
    response = client.post('/api/v1/analyze', content=json.dumps(body, ensure_ascii=True),
                           headers={'Content-Type': 'application/json'})
    assert response.status_code == 422
    assert 'secret@example.com' not in response.text
    assert 'a'*100 not in response.text
    assert response.headers['cache-control'] == 'no-store'


def test_malformed_json_body_limit_and_cors(client):
    response = client.post('/api/v1/analyze', content='{"text":"secret@example.com",',
                           headers={'Content-Type': 'application/json'})
    assert response.status_code == 422
    assert 'secret@example.com' not in response.text
    assert client.post('/api/v1/analyze', content=b'x'*262145).status_code == 413
    preflight = client.options('/api/v1/analyze', headers={'Origin': 'http://localhost:5173',
                                'Access-Control-Request-Method': 'POST'})
    assert preflight.headers['access-control-allow-origin'] == 'http://localhost:5173'
    assert client.get('/api/v1/examples').status_code == 200
    assert client.get('/api/v1/evaluation').json()['status'] == 'not_evaluated'


def test_hybrid_combines_injected_test_detector_and_rules():
    # Deterministic test double only; no pretrained or fake production checkpoint.
    text = 'Alice at a@example.com'
    registry = SimpleNamespace(ready=True, version='test-only', failure=None, lock=Lock(), load=lambda: None,
                               nlp=lambda value: SimpleNamespace(ents=[SimpleNamespace(start_char=0, end_char=5, label_='PERSON')]))
    from backend.app.nlp import engine
    with TestClient(create_app(registry)) as client:
        balanced = client.post('/api/v1/analyze', json={'text': text}).json()
        expected = ['PERSON'] if engine.PIPELINE == 'v3' and engine.BASE == 'ner' and not engine.STEPS else ['PERSON', 'EMAIL']
        assert [s['label'] for s in balanced['spans']] == expected
        analyzed = client.post('/api/v1/analyze', json={'text': text, 'sensitivity': 'recall'}).json()
        assert [s['label'] for s in analyzed['spans']] == ['PERSON', 'EMAIL']
        result = client.post('/api/v1/render', json=render_body(text, analyzed))
        assert result.json()['masked_text'] == '[PERSON_1] at [EMAIL_1]'


def test_unexpected_detector_failure_is_sanitized_without_server_exception():
    def fail(text):
        raise RuntimeError('secret@example.com')
    registry = SimpleNamespace(ready=True, version='test-only', failure=None, lock=Lock(), load=lambda: None, nlp=fail)
    with TestClient(create_app(registry)) as client:
        response = client.post('/api/v1/analyze', json={'text': 'secret@example.com'})
        assert response.status_code == 500
        assert response.json() == {'error': {'code': 'INTERNAL_ERROR'}}
        assert response.headers['cache-control'] == 'no-store'


def test_annotate_assigns_ids_and_rejects_overlap(client):
    text = 'Contact Ann at ann@example.com'
    digest = __import__('hashlib').sha256(text.encode()).hexdigest()
    body = {'text': text, 'document_hash': digest,
            'spans': [{'start': 8, 'end': 11, 'label': 'PERSON'}, {'start': 15, 'end': 30, 'label': 'EMAIL', 'detectors': ['regex:email-v2']}]}
    response = client.post('/api/v1/annotate', json=body)
    assert response.status_code == 200
    spans = response.json()['spans']
    assert [s['placeholder'] for s in spans] == ['[PERSON_1]', '[EMAIL_1]'] and spans[0]['detectors'] == ['manual']
    rendered = client.post('/api/v1/render', json={'text': text, 'document_hash': digest, 'style': 'partial',
                                                   'spans': [{k: s[k] for k in ['id', 'start', 'end', 'label']} for s in spans],
                                                   'selected_ids': [s['id'] for s in spans]})
    assert rendered.json()['masked_text'] == 'Contact A. at a***@example.com'
    body['spans'].append({'start': 9, 'end': 12, 'label': 'PERSON'})
    assert client.post('/api/v1/annotate', json=body).status_code == 422
    body['document_hash'] = '0' * 64
    assert client.post('/api/v1/annotate', json=body).status_code == 409


def test_surrogate_style_is_consistent():
    from backend.app.nlp.entities import Candidate
    from backend.app.nlp.pseudonymizer import annotate, render
    text = 'Ann Lee called Ann Lee at 555-123-4567'
    spans = [Candidate(0, 7, 'PERSON', ()), Candidate(15, 22, 'PERSON', ()), Candidate(26, 38, 'PHONE', ())]
    ids = [e['id'] for e in annotate(text, spans)]
    out = render(text, spans, ids, 'surrogate')['masked_text']
    assert out == 'Alex Morgan called Alex Morgan at 555-0101'
    assert render(text, spans, ids, 'partial')['masked_text'] == 'A. L. called A. L. at ***-***-4567'
