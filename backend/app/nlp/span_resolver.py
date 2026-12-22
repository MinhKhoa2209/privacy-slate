from .entities import Candidate

# Cue-backed identifiers win over a phone-shaped reading of the same digits.
PRIORITY = {'EMAIL': 0, 'NATIONAL_ID': 1, 'TAX_ID': 1, 'PASSPORT': 1, 'BANK_ACCOUNT': 1, 'PHONE': 2, 'ADDRESS': 3, 'PERSON': 4}
# A street named after a person ("89 Võ Thị Sáu, Quận 3") is part of an address, not a name.


def resolve(text: str, candidates: list[Candidate]) -> tuple[list[Candidate], list[str]]:
    merged = {}
    for item in candidates:
        if item.label not in PRIORITY or not 0 <= item.start < item.end <= len(text):
            raise ValueError('Invalid detector span.')
        key = (item.start, item.end, item.label)
        previous = merged.get(key)
        sources = set(item.detectors) | (set(previous.detectors) if previous else set())
        merged[key] = Candidate(item.start, item.end, item.label, tuple(sorted(sources)))
    kept, warnings = [], []
    for item in sorted(merged.values(), key=lambda x: (PRIORITY[x.label], -(x.end-x.start), x.start, x.end)):
        if any(item.start < old.end and old.start < item.end for old in kept):
            warnings.append('OVERLAPPING_CANDIDATES_RESOLVED')
        else:
            kept.append(item)
    return sorted(kept, key=lambda x: (x.start, x.end)), sorted(set(warnings))
