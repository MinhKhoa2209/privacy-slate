from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.services.model_registry import ModelRegistry


def test_built_spa_routes_and_assets_do_not_shadow_api(tmp_path, monkeypatch):
    import backend.app.main as module
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    build = tmp_path/'frontend/dist'
    (build/'assets').mkdir(parents=True)
    (build/'index.html').write_text('<html>local app</html>')
    (build/'slate.svg').write_text('<svg/>')
    (build/'assets/app.js').write_text('export const local = true;')
    with TestClient(create_app(ModelRegistry(tmp_path/'absent'))) as client:
        for path in ['/', '/workspace', '/evaluation']:
            response = client.get(path)
            assert response.status_code == 200
            assert response.text == '<html>local app</html>'
            assert response.headers['cache-control'] == 'no-store'
        assert client.get('/assets/app.js').text == 'export const local = true;'
        assert client.get('/slate.svg').text == '<svg/>'
        assert client.get('/api/v1/unknown').status_code == 404
        assert client.get('/api/v1/health').status_code == 503
        assert client.get('/arbitrary-file').status_code == 404
        assert client.get('/assets/%2e%2e/%2e%2e/requirements-runtime.in').status_code == 404


def test_missing_build_returns_explicit_404(client):
    response = client.get('/workspace')
    assert response.status_code == 404
    assert response.json()['error']['code'] == 'FRONTEND_BUILD_NOT_FOUND'
