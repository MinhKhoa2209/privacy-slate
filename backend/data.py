"""Dataset parsing, strict source annotation checks and canonical label mapping."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAPPING = json.loads((ROOT / 'configs/entity_mapping.json').read_text(encoding='utf-8'))


def parse_spans(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = ast.literal_eval(value)  # Pinned source uses Python-literal strings, never eval().
    if not isinstance(value, list):
        raise ValueError('spans_not_a_list')
    return value


def normalize_record(row):
    text = row.get('text')
    if not isinstance(text, str) or not text.strip():
        raise ValueError('missing_text')
    spans = parse_spans(row['spans'])
    canonical = []
    for span in spans:
        a, b, label = span['start'], span['end'], span['label']
        if type(a) is not int or type(b) is not int or not 0 <= a < b <= len(text):
            raise ValueError('source_offset_invalid')
        if 'text' in span and span['text'] != text[a:b]:
            raise ValueError('source_substring_mismatch')
        if label in MAPPING['labels']:
            canonical.append({'start': a, 'end': b, 'label': MAPPING['labels'][label]})
    canonical = [dict(start=a, end=b, label=l) for a,b,l in
                 sorted({(s['start'], s['end'], s['label']) for s in canonical})]
    merged = []
    for span in canonical:
        if merged and span['start'] < merged[-1]['end']:
            raise ValueError('canonical_spans_overlap')
        if (merged and span['label'] == merged[-1]['label'] == 'PERSON'
                and text[merged[-1]['end']:span['start']].isspace()):
            merged[-1]['end'] = span['end']
        else:
            merged.append(span.copy())
    group = hashlib.sha256(' '.join(text.casefold().split()).encode()).hexdigest()
    return {'uid': row['uid'], 'group_id': group, 'text': text, 'entities': merged,
            'domain': row.get('domain'), 'locale': row.get('locale')}
