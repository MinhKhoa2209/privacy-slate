import hashlib
import re
from .entities import LABELS, Candidate, document_hash, entity_id


def identity_key(label: str, value: str) -> str:
    if label in ('PERSON', 'ADDRESS'):
        return ' '.join(value.casefold().split())
    if label == 'EMAIL':
        if '@' not in value:
            return value  # A false-positive NER boundary must not crash rendering.
        local, domain = value.rsplit('@', 1)
        return local + '@' + domain.lower()
    if label == 'PHONE':
        return ''.join(c for c in value if c.isdigit()) or value.casefold()
    if label == 'IP_ADDRESS':
        return value.casefold()
    return ''.join(c for c in value.casefold() if c.isalnum()) or value


def annotate(text: str, spans: list[Candidate]) -> list[dict]:
    digest = document_hash(text)
    reserved = {label: {int(n) for n in re.findall(r'\[' + label + r'_(\d+)\]', text)}
                for label in LABELS}
    mapping, result = {}, []
    for span in spans:
        value = text[span.start:span.end]
        key = (span.label, identity_key(span.label, value))
        if key not in mapping:
            number = 1
            while number in reserved[span.label]:
                number += 1
            reserved[span.label].add(number)
            mapping[key] = f'[{span.label}_{number}]'
        result.append({
            'id': entity_id(digest, span.start, span.end, span.label),
            'start': span.start, 'end': span.end, 'label': span.label,
            'detectors': list(span.detectors),
            'group_id': hashlib.sha256(f'{digest}:{key}'.encode()).hexdigest()[:20],
            'placeholder': mapping[key], 'confidence': None,
        })
    return result


FAKE_NAMES = ['Alex Morgan', 'Jordan Lee', 'Taylor Reed', 'Casey Quinn', 'Riley Brooks', 'Avery Hayes', 'Morgan Blake',
              'Jamie Cole', 'Drew Parker', 'Skyler Gray', 'Rowan Ellis', 'Harper Lane']
KEEP_LAST = {'PHONE': 4, 'CREDIT_CARD': 4}


def partial(label: str, value: str) -> str:
    """Keep a hint for the reader, hide the identifying part."""
    if label == 'EMAIL' and '@' in value:
        local, domain = value.rsplit('@', 1)
        return (local[:1] + '***@' + domain) if local else '***@' + domain
    if label == 'PERSON':
        parts = [p for p in value.split() if p[:1].isalpha()]
        return ' '.join(p[0].upper() + '.' for p in parts) if parts else '***'
    if label == 'ADDRESS':
        return '***'
    if label == 'DATE_OF_BIRTH':  # keep a four-digit year only
        year = re.search(r'(?<!\d)(?:19|20)\d{2}(?!\d)', value)
        keep = set(range(*year.span())) if year else set()
        return ''.join(c if not c.isalnum() or i in keep else '*' for i, c in enumerate(value))
    marks = [i for i, c in enumerate(value) if (c.isdigit() if label == 'PHONE' else c.isalnum())]
    keep = set(marks[-KEEP_LAST.get(label, 3):]) if len(marks) > KEEP_LAST.get(label, 3) else set()
    return ''.join('*' if i in marks and i not in keep else c for i, c in enumerate(value))


def surrogate(label: str, number: int) -> str:
    """Readable fake value, consistent per placeholder and taken from ranges reserved for examples or never issued."""
    if label == 'PERSON':
        name = FAKE_NAMES[(number - 1) % len(FAKE_NAMES)]
        return name if number <= len(FAKE_NAMES) else f'{name} {number}'
    return {'EMAIL': f'user{number}@example.com',
            'PHONE': f'555-01{number % 100:02d}',
            'ADDRESS': f'{number} Example Street',
            'DATE_OF_BIRTH': f'1900-01-{(number - 1) % 28 + 1:02d}',
            'GOV_ID': f'000-00-{number % 10000:04d}',
            'CREDIT_CARD': f'0000 0000 0000 {number % 10000:04d}',
            'BANK_ACCOUNT': f'000000{number % 10000:04d}',
            'IP_ADDRESS': f'192.0.2.{(number - 1) % 254 + 1}'}[label]


def replacements(text: str, spans: list[Candidate], selected_ids: list[str], style: str = 'placeholder'):
    """Selected spans with the text that replaces them, plus all annotated entities."""
    selected = set(selected_ids)
    if len(selected) != len(selected_ids):
        raise ValueError('Duplicate selected IDs.')
    entities = annotate(text, spans)
    if not selected.issubset({e['id'] for e in entities}):
        raise ValueError('Selected ID does not exist in the document.')
    chosen = []
    for entity in entities:
        if entity['id'] not in selected:
            continue
        value = text[entity['start']:entity['end']]
        if style == 'partial':
            replacement = partial(entity['label'], value)
        elif style == 'surrogate':
            replacement = surrogate(entity['label'], int(entity['placeholder'].rsplit('_', 1)[1].rstrip(']')))
        else:
            replacement = entity['placeholder']
        chosen.append({**entity, 'value': value, 'replacement': replacement})
    return chosen, entities


def render(text: str, spans: list[Candidate], selected_ids: list[str], style: str = 'placeholder') -> dict:
    chosen, entities = replacements(text, spans, selected_ids, style)
    parts, position = [], 0
    for entity in chosen:
        parts.extend([text[position:entity['start']], entity['replacement']])
        position = entity['end']
    parts.append(text[position:])
    replaced = len(chosen)
    warnings = ['REVIEW_OUTPUT_BEFORE_SHARING']
    if style == 'partial':
        warnings.append('PARTIAL_MASK_KEEPS_FRAGMENTS')
    if style == 'surrogate':
        warnings.append('SURROGATES_ARE_FAKE_VALUES')
    if len(entities) > replaced:
        warnings.append('DETECTED_ENTITIES_RETAINED_BY_SELECTION')
    return {'document_hash': document_hash(text), 'masked_text': ''.join(parts),
            'replaced_occurrences': replaced, 'retained_occurrences': len(entities)-replaced,
            'unique_replacements': len({e['group_id'] for e in chosen}), 'warnings': warnings}
