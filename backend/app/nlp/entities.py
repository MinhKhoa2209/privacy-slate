from dataclasses import dataclass
import hashlib

LABELS = ('PERSON', 'EMAIL', 'PHONE', 'NATIONAL_ID', 'TAX_ID', 'PASSPORT', 'BANK_ACCOUNT', 'ADDRESS')


@dataclass(frozen=True)
class Candidate:
    start: int
    end: int
    label: str
    detectors: tuple[str, ...]


def document_hash(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def entity_id(digest: str, start: int, end: int, label: str) -> str:
    return hashlib.sha256(f'{digest}:{start}:{end}:{label}'.encode()).hexdigest()[:20]
