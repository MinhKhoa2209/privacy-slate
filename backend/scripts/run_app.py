"""Run local frontend + backend together; Ctrl+C stops only these child trees."""
from _bootstrap import ROOT
import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def stop_owned(process):
    if process.poll() is not None:
        return
    if os.name == 'nt':
        # PIDs come only from this helper's own Popen objects, never a port scan.
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        import signal
        os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--open', action='store_true', help='Open the local app in the default browser.')
    parser.add_argument('--production', action='store_true', help='Serve frontend/dist on port 8000; no Node process required.')
    args = parser.parse_args()
    node = shutil.which('node')
    vite = ROOT/'frontend/node_modules/vite/bin/vite.js'
    if args.production and not (ROOT/'frontend/dist/index.html').is_file():
        raise SystemExit('Build the frontend first: run npm ci and npm run build in frontend.')
    if not args.production and (not node or not vite.is_file()):
        raise SystemExit('Install Node.js 22.12+ and run npm ci in frontend first.')
    ports = [8000] if args.production else [8000, 5173]
    app_url = f'http://127.0.0.1:{8000 if args.production else 5173}/workspace'
    for port in ports:
        with socket.socket() as probe:
            try:
                probe.bind(('127.0.0.1', port))
            except OSError:
                raise SystemExit(f'Port {port} is in use. Stop your existing server before running this helper.')
    flags = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}
    children = []
    try:
        children.append(subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.app.main:app',
                                         '--host', '127.0.0.1', '--port', '8000', '--no-access-log'], cwd=ROOT, **flags))
        if not args.production:
            children.append(subprocess.Popen([node, str(vite), '--host', '127.0.0.1', '--port', '5173', '--strictPort'], cwd=ROOT/'frontend', **flags))
        for port in ports:
            for _ in range(100):
                if any(child.poll() is not None for child in children):
                    raise RuntimeError('A server exited during startup; check the output above.')
                try:
                    with urlopen(f'http://127.0.0.1:{port}/'+('api/v1/health' if port == 8000 else ''), timeout=1):
                        break
                except HTTPError as error:
                    if error.code == 503:
                        print('Backend is running but NER is not ready; the UI will show this state.', flush=True)
                        break
                    raise
                except (URLError, TimeoutError):
                    time.sleep(0.2)
            else:
                raise TimeoutError(f'Server on port {port} did not start.')
        print(f'\nPrivacy Slate: {app_url}\nAPI docs: http://127.0.0.1:8000/docs\nPress Ctrl+C here to stop owned servers.\n', flush=True)
        if args.open:
            webbrowser.open(app_url)
        while all(child.poll() is None for child in children):
            time.sleep(0.25)
    except KeyboardInterrupt:
        print('\nStopping Privacy Slate...', flush=True)
    finally:
        for child in reversed(children):
            stop_owned(child)


if __name__ == '__main__':
    main()
