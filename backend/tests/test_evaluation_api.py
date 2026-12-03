import json


def test_no_metrics_does_not_create_placeholder_scores(client):
    response = client.get('/api/v1/evaluation')
    assert response.status_code == 200
    assert response.json()['status'] == 'not_evaluated'
    assert response.json()['metrics'] is None
    assert response.json()['training'] is None
    assert response.json()['error_examples'] is None


def test_historical_report_is_marked_stale_and_mismatched_examples_hidden(client, tmp_path):
    directory = tmp_path/'artifacts'
    directory.mkdir()
    (directory/'metrics.json').write_text(json.dumps({'model_version': 'old-version'}))
    (directory/'error_examples.json').write_text(json.dumps({'model_version': 'unrelated-version', 'examples': []}))
    result = client.get('/api/v1/evaluation').json()
    assert result['status'] == 'stale_checkpoint'
    assert result['training'] is None
    assert result['error_examples'] is None


def test_figure_routes_are_whitelisted_and_cache_disabled(client, tmp_path):
    assert client.get('/api/v1/evaluation/figures/training_curves.png').status_code == 404
    assert client.get('/api/v1/evaluation/figures/unknown.png').status_code == 422
    figures = tmp_path/'reports/figures'
    figures.mkdir(parents=True)
    (figures/'training_curves.png').write_bytes(b'\x89PNG\r\n\x1a\n')
    response = client.get('/api/v1/evaluation/figures/training_curves.png')
    assert response.status_code == 200
    assert response.headers['cache-control'] == 'no-store'
    assert response.headers['content-type'] == 'image/png'
    assert response.content == b'\x89PNG\r\n\x1a\n'
