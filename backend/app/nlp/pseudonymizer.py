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
    return ''.join(c for c in value if c.isdigit()) or value.casefold()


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


VI_FAKE_NAMES = ['Nguyễn Văn A', 'Trần Thị B', 'Lê Văn C', 'Phạm Thị D', 'Hoàng Văn E', 'Vũ Thị G', 'Đỗ Văn H',
                 'Bùi Thị K', 'Đặng Văn L', 'Ngô Thị M']
VI_HINT = set('ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ')
FAKE_NAMES = ['Alex Morgan', 'Jordan Lee', 'Taylor Reed', 'Casey Quinn', 'Riley Brooks', 'Avery Hayes', 'Morgan Blake',
              'Jamie Cole', 'Drew Parker', 'Skyler Gray', 'Rowan Ellis', 'Harper Lane']


def partial(label: str, value: str) -> str:
    """Keep a hint for the reader, hide the identifying part."""
    if label == 'EMAIL' and '@' in value:
        local, domain = value.rsplit('@', 1)
        return (local[:1] + '***@' + domain) if local else '***@' + domain
    if label == 'PHONE':
        digits = [i for i, c in enumerate(value) if c.isdigit()]
        keep = set(digits[-4:])
        return ''.join(c if (not c.isdigit() or i in keep) else '*' for i, c in enumerate(value))
    if label == 'ADDRESS':  # keep the last component (city or province) only
        parts = [p.strip() for p in value.split(',')]
        return '***, ' + parts[-1] if len(parts) > 1 else '***'
    if label != 'PERSON':  # identifiers: keep the last 3 characters only
        keep = {i for i, c in enumerate(value) if c.isalnum()}
        last = set(sorted(keep)[-3:])
        return ''.join(c if (not c.isalnum() or i in last) else '*' for i, c in enumerate(value))
    parts = [p for p in value.split() if p[:1].isalpha()]
    return ' '.join(p[0].upper() + '.' for p in parts) if parts else '***'


def surrogate(label: str, number: int, value: str = '') -> str:
    """Readable fake value, consistent per placeholder; reserved example domain, 555-01xx and the unused Vietnamese 010x prefix."""
    if label == 'EMAIL':
        return f'user{number}@example.com'
    if label == 'PHONE':
        return f'0100 000 {number % 1000:03d}' if value.lstrip('(').startswith(('0', '+84', '84')) else f'555-01{number % 100:02d}'
    if label == 'NATIONAL_ID':
        return f'000000000{number % 1000:03d}'
    if label == 'TAX_ID':
        return f'0000000{number % 1000:03d}'
    if label == 'PASSPORT':
        return f'X0000{number % 1000:03d}'
    if label == 'BANK_ACCOUNT':
        return f'0000000{number % 1000:03d}'
    if label == 'ADDRESS':
        return f'Số {number} đường Giả Định, phường Mẫu, quận Ví Dụ'
    vi = any(c in VI_HINT for c in value.lower()) or value.split()[:1] in (['Nguyen'], ['Tran'], ['Pham'], ['Hoang'])
    names = VI_FAKE_NAMES if vi else FAKE_NAMES
    name = names[(number - 1) % len(names)]
    if vi:
        return name if number <= len(names) else f'{name}{number}'
    return name if number <= len(FAKE_NAMES) else f'{name} {number}'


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
            replacement = surrogate(entity['label'], int(entity['placeholder'].rsplit('_', 1)[1].rstrip(']')), value)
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
