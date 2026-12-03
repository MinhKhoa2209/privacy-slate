import hashlib
from pathlib import Path


def checkpoint_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.rglob('*') if p.is_file()):
        digest.update(item.relative_to(path).as_posix().encode())
        with item.open('rb') as source:
            for block in iter(lambda: source.read(1024*1024), b''):
                digest.update(block)
    return digest.hexdigest()
