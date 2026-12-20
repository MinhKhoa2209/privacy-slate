"""Package source, frozen checkpoints and built UI; exclude data/env/cache trees."""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    release_date = datetime.now(timezone(timedelta(hours=7))).date()
    parser.add_argument('--output', type=Path, default=ROOT/f'releases/privacy-slate-demo-{release_date}.zip')
    args = parser.parse_args()
    v3 = ROOT/'reports/v3/final_verification.json'
    verification = json.loads((v3 if v3.exists() else ROOT/'reports/final_verification.json').read_text(encoding='utf-8'))
    if verification['status'] != 'passed':
        raise ValueError('Run verify_v3.py (or verify_handoff.py for v2) successfully before packaging.')
    lock = json.loads((ROOT/'frontend/package-lock.json').read_text(encoding='utf-8'))
    notices = []
    for relative, metadata in sorted(lock.get('packages', {}).items()):
        if not relative.startswith('node_modules/') or metadata.get('dev'):
            continue
        package = ROOT/'frontend'/relative
        if not (package/'package.json').is_file():
            continue
        details = json.loads((package/'package.json').read_text(encoding='utf-8'))
        name = details.get('name', relative)
        destination = ROOT/'docs/notices/npm'/re.sub(r'[^A-Za-z0-9_.-]+', '_', name)
        destination.mkdir(parents=True, exist_ok=True)
        copied = []
        for source in package.iterdir():
            if source.is_file() and source.name.lower().startswith(('license', 'licence', 'copying', 'notice')):
                (destination/source.name).write_bytes(source.read_bytes())
                copied.append(source.name)
        notices.append({'name': name, 'version': details.get('version'), 'license': details.get('license'),
                        'license_files': copied, 'source': f'https://www.npmjs.com/package/{name}'})
    (ROOT/'docs/notices/npm').mkdir(parents=True, exist_ok=True)
    (ROOT/'docs/notices/npm-manifest.json').write_text(json.dumps(notices, indent=2), encoding='utf-8')
    files = {}
    excluded = {'__pycache__', 'node_modules', '.venv', '.venv-cpu', '.pytest_cache', 'test-results', 'playwright-report'}
    def add(path):
        if not path.is_file() or path.is_symlink() or excluded.intersection(path.relative_to(ROOT).parts) or path.suffix in {'.pyc', '.tsbuildinfo', '.log'}:
            return
        if not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError('A packaged file resolves outside the project.')
        relative = path.relative_to(ROOT).as_posix()
        if relative in {'reports/delivery_package.json', 'reports/package_rehearsal.json'}:
            return
        files[relative] = path.read_bytes()
    for name in ['docs/README.md', 'docs/plan.md', 'pyproject.toml', '.editorconfig', '.gitattributes', '.gitignore', '.env.example', 'docs/THIRD_PARTY_NOTICES.md']:
        add(ROOT/name)
    for path in ROOT.glob('requirements-*'):
        add(path)
    for directory in ['.github', 'backend', 'configs', 'docs', 'reports', 'data/demo', 'frontend/src', 'frontend/public', 'frontend/tests', 'frontend/dist', 'artifacts/ner']:
        for path in (ROOT/directory).rglob('*'):
            add(path)
    for path in (ROOT/'frontend').iterdir():
        add(path)
    for path in (ROOT/'artifacts').glob('*.json'):
        if path.name != 'release_manifest.json':
            add(path)
    # v3 provenance (manifests, experiment summaries) without run checkpoints, pretraining or vectors;
    # the promoted checkpoint in artifacts/ner already embeds any static vectors it uses.
    for path in (ROOT/'artifacts/v3').rglob('*.json'):
        if not {'runs', 'pretrain', 'smoke'}.intersection(path.relative_to(ROOT/'artifacts/v3').parts):
            add(path)
    for path in (ROOT/'artifacts/history/v2').rglob('*'):
        add(path)
    manifest = {'project': 'Privacy Slate', 'created_at_utc': datetime.now(timezone.utc).isoformat(),
                'model_version': verification['model_version'], 'verification': verification['status'],
                'excluded': ['virtualenvs', 'node_modules', 'raw/processed/benchmark dataset', 'smoke/aborted training runs'],
                'files': {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for name, data in sorted(files.items())}}
    payload = json.dumps(manifest, indent=2).encode()
    files['artifacts/release_manifest.json'] = payload
    (ROOT/'artifacts/release_manifest.json').write_bytes(payload)
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_suffix('.zip.part')
    with zipfile.ZipFile(partial, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo('privacy-slate/'+name, date_time=(*release_date.timetuple()[:3], 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with zipfile.ZipFile(partial) as archive:
        if archive.testzip() is not None:
            raise ValueError('ZIP CRC validation failed.')
        for name, metadata in manifest['files'].items():
            if hashlib.sha256(archive.read('privacy-slate/'+name)).hexdigest() != metadata['sha256']:
                raise ValueError('Archive content hash mismatch.')
    partial.replace(output)
    checksum = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix('.zip.sha256').write_text(checksum+'  '+output.name+'\n', encoding='utf-8')
    report = {'status': 'passed', 'archive': str(output), 'bytes': output.stat().st_size,
              'files': len(files), 'sha256': checksum, 'crc_and_file_hash_verification': 'passed',
              'model_version': verification['model_version'], 'raw_dataset_included': False,
              'python_dependencies_included': False, 'setup_note': 'Install locked runtime dependencies once before offline demo.'}
    (ROOT/'reports/delivery_package.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
