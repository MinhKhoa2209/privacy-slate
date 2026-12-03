import hashlib
import re
from .entities import Candidate, document_hash, entity_id


def identity_key(label: str, value: str) -> str:
    if label == 'PERSON':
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
                for label in ['PERSON', 'EMAIL', 'PHONE']}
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


def render(text: str, spans: list[Candidate], selected_ids: list[str]) -> dict:
    selected = set(selected_ids)
    if len(selected) != len(selected_ids):
        raise ValueError('Duplicate selected IDs.')
    entities = annotate(text, spans)
    if not selected.issubset({e['id'] for e in entities}):
        raise ValueError('Selected ID does not exist in the document.')
    parts, position, replaced, groups = [], 0, 0, set()
    for entity in entities:
        if entity['id'] not in selected:
            continue
        parts.extend([text[position:entity['start']], entity['placeholder']])
        position = entity['end']
        replaced += 1
        groups.add(entity['group_id'])
    parts.append(text[position:])
    warnings = ['REVIEW_OUTPUT_BEFORE_SHARING']
    if len(entities) > replaced:
        warnings.append('DETECTED_ENTITIES_RETAINED_BY_SELECTION')
    return {'document_hash': document_hash(text), 'masked_text': ''.join(parts),
            'replaced_occurrences': replaced, 'retained_occurrences': len(entities)-replaced,
            'unique_replacements': len(groups), 'warnings': warnings}
