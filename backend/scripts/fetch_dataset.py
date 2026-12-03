"""Download the original, revision-pinned NVIDIA dataset and verify SHA-256."""
from _bootstrap import ROOT
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

REPOSITORY = 'nvidia/Nemotron-PII'
REVISION = 'b70ffaf5ff39e079776134c5bf4381f00a9fd1ed'
FILES = {
    'data/train-00000-of-00001.parquet': '9cb1a88c339ab84ddbc35ccdde4f6bb713300f5585881f9e02b8db1e0dfdbece',
    'data/test-00000-of-00001.parquet': '1a4b0512ecb5370f0992d29d0f9c07351e6de13f0d7ea33bb18cecb984780247',
}


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def download(url, target, expected=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and (expected is None or sha256(target) == expected):
        print('Already present:', target.name, flush=True)
        return
    partial = target.with_suffix(target.suffix + '.part')
    for attempt in range(3):
        try:
            size, milestone = 0, 0
            with urlopen(Request(url, headers={'User-Agent': 'PrivacySlate-Academic/0.1'}), timeout=90) as source, partial.open('wb') as out:
                while block := source.read(4 * 1024 * 1024):
                    out.write(block)
                    size += len(block)
                    if size // (32 * 1024 * 1024) > milestone:
                        milestone = size // (32 * 1024 * 1024)
                        print(f'{target.name}: {size / 1024**2:.0f} MiB', flush=True)
            if expected and sha256(partial) != expected:
                raise ValueError(f'Checksum mismatch: {target.name}')
            partial.replace(target)
            return
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'data/raw/nemotron-pii')
    args = parser.parse_args()
    result = []
    for remote, expected in {**FILES, 'README.md': None}.items():
        url = f'https://huggingface.co/datasets/{REPOSITORY}/resolve/{REVISION}/{remote}?download=true'
        path = args.output / remote
        download(url, path, expected)
        result.append({'path': str(path.relative_to(args.output)), 'bytes': path.stat().st_size,
                       'sha256': sha256(path), 'url': url})
    manifest = {'repository': REPOSITORY, 'revision': REVISION,
                'downloaded_at_utc': datetime.now(timezone.utc).isoformat(),
                'license_from_dataset_card': 'CC-BY-4.0', 'files': result}
    destination = ROOT / 'artifacts/dataset_manifest.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('Verified dataset and manifest:', destination, flush=True)


if __name__ == '__main__':
    main()
