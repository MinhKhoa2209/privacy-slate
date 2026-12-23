from dataclasses import dataclass
import hashlib

# Every type the API accepts. The types the current model detects are `engine.SERVED` (configs/rules.json).
LABELS = ('PERSON', 'EMAIL', 'PHONE', 'ADDRESS', 'DATE_OF_BIRTH', 'GOV_ID', 'CREDIT_CARD', 'BANK_ACCOUNT', 'IP_ADDRESS')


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
