from .entities import Candidate

# Strict formats win over looser ones that can read the same characters.
PRIORITY = {'EMAIL': 0, 'IP_ADDRESS': 1, 'CREDIT_CARD': 2, 'GOV_ID': 3, 'BANK_ACCOUNT': 4, 'DATE_OF_BIRTH': 5, 'PHONE': 6,
            'ADDRESS': 7, 'PERSON': 8}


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
