"""Exercise the actual Uvicorn HTTP server with synthetic input, then stop it."""
from _bootstrap import ROOT
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1',
         '--port', str(port), '--no-access-log'], cwd=ROOT,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def request(path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(f'http://127.0.0.1:{port}/api/v1/{path}', data=data,
                      headers={'Content-Type': 'application/json'})
        try:
            response = urlopen(req, timeout=10)
        except HTTPError as exc:
            response = exc
        with response:
            return response.status, json.load(response), response.headers

    try:
        for _ in range(75):
            if process.poll() is not None:
                raise RuntimeError('Uvicorn exited before readiness check.')
            try:
                status, health, _ = request('health')
                break
            except URLError:
                time.sleep(0.2)
        else:
            raise TimeoutError('Uvicorn did not start.')
        assert status == (200 if health['ready'] else 503)
        text = '😀 Contact alice@example.com; call +1 202-555-0147.\r\n'
        code, analyzed, headers = request('analyze', {'text': text, 'mode': 'regex'})
        assert code == 200 and headers['Cache-Control'] == 'no-store'
        assert [e['label'] for e in analyzed['spans']] == ['EMAIL', 'PHONE']
        refs = [{k: e[k] for k in ['id', 'start', 'end', 'label']} for e in analyzed['spans']]
        code, rendered, _ = request('render', {'text': text, 'document_hash': analyzed['document_hash'],
                                               'spans': refs, 'selected_ids': [e['id'] for e in refs]})
        assert code == 200 and rendered['masked_text'] == '😀 Contact [EMAIL_1]; call [PHONE_1].\r\n'
        assert request('examples')[0] == 200
        evaluation = request('evaluation')
        assert evaluation[0] == 200
        hybrid_report = None
        if health['ready']:
            hybrid_text = '😀 Please contact Alice Smith at alice@example.com or call +1 202-555-0147.\r\n'
            hybrid_status, hybrid, _ = request('analyze', {'text': hybrid_text})
            assert hybrid_status == 200 and hybrid['mode'] == 'hybrid'
            assert hybrid['engine_version'] == health['engine_version']
            references = [{k: e[k] for k in ['id', 'start', 'end', 'label']} for e in hybrid['spans']]
            render_status, result, _ = request('render', {
                'text': hybrid_text, 'document_hash': hybrid['document_hash'],
                'spans': references, 'selected_ids': [e['id'] for e in references]})
            assert render_status == 200
            assert result['replaced_occurrences'] == len(references)
            parts, position = [], 0
            for entity in hybrid['spans']:
                parts.extend([hybrid_text[position:entity['start']], entity['placeholder']])
                position = entity['end']
            parts.append(hybrid_text[position:])
            assert result['masked_text'] == ''.join(parts)
            hybrid_report = {'analyze_http_status': hybrid_status, 'render_http_status': render_status,
                             'engine_version': hybrid['engine_version'],
                             'detected_types_in_synthetic_example': sorted({e['label'] for e in references})}
        report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'status': 'passed',
                  'server': 'uvicorn actual HTTP on loopback', 'health_http_status': status,
                  'project_ner_ready': health['ready'], 'regex_analyze_entities': len(refs),
                  'hybrid_verification': hybrid_report,
                  'unicode_and_crlf_render_verified': True, 'no_store_verified': True,
                  'evaluation_status': evaluation[1]['status']}
        (ROOT/'reports/backend_verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report, indent=2))
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


if __name__ == '__main__':
    main()
