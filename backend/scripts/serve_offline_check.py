"""Verification worker: CPU-only backend with process-scoped external network denial.

This does not change Windows networking. Loopback remains available for the UI.
"""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import importlib.util
import ipaddress
import json
import os
import socket
import sys


def install_network_guard():
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_lookup = socket.getaddrinfo

    def allowed(host):
        if host in (None, 'localhost', b'localhost'):
            return
        try:
            if ipaddress.ip_address(host.decode() if isinstance(host, bytes) else host).is_loopback:
                return
        except ValueError:
            pass
        raise OSError('EXTERNAL_NETWORK_DISABLED_FOR_VERIFICATION')

    def connect(sock, address):
        if isinstance(address, tuple):
            allowed(address[0])
        return original_connect(sock, address)

    def connect_ex(sock, address):
        if isinstance(address, tuple):
            allowed(address[0])
        return original_connect_ex(sock, address)

    def lookup(host, *args, **kwargs):
        allowed(host)
        return original_lookup(host, *args, **kwargs)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
    socket.getaddrinfo = lookup
    try:
        socket.create_connection(('external-network-check.invalid', 443), timeout=0.1)
    except OSError as exc:
        if str(exc) != 'EXTERNAL_NETWORK_DISABLED_FOR_VERIFICATION':
            raise
    else:
        raise AssertionError('Network guard did not reject an external destination.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8010)
    args = parser.parse_args()
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
    os.environ['HF_HUB_OFFLINE'] = '1'
    install_network_guard()
    import uvicorn
    from backend.app.main import create_app
    from backend.app.services.model_registry import ModelRegistry
    from backend.app.nlp.engine import VERSION
    registry = ModelRegistry()
    load = registry.load

    def checked_load():
        load()
        if not registry.ready or registry.nlp.get_pipe('ner').model.ops.name != 'numpy':
            raise RuntimeError('Verification requires a ready NumPy CPU checkpoint.')
        report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'status': 'passed',
                  'model_version': registry.version, 'backend': 'numpy', 'python': sys.executable,
                  'rules_version': VERSION,
                  'cupy_installed': importlib.util.find_spec('cupy') is not None,
                  'external_network_denial_self_test': 'passed',
                  'scope': 'worker process; non-loopback DNS/connect rejected; Windows adapters unchanged'}
        (ROOT/'reports/offline_runtime_environment.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    registry.load = checked_load
    uvicorn.run(create_app(registry), host='127.0.0.1', port=args.port, access_log=False, log_level='warning')


if __name__ == '__main__':
    main()
