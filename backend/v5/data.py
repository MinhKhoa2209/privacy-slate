"""v5 records: nine labels from the pinned Nemotron-PII files (configs/v5/label_policy.json)."""
from collections import Counter
import json
import re
from pathlib import Path

from backend.v5.records import InvalidRecord, group_id, parse_spans

ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = ROOT / 'configs/v5/label_policy.json'
POLICY = json.loads(POLICY_PATH.read_text(encoding='utf-8'))
LABELS = tuple(POLICY['labels'])
PRIMARY = POLICY['primary_mapping']
CONTRAST = POLICY['contrast_mapping']
TITLE = re.compile(r'^(?:Dr|Mr|Mrs|Ms|Miss|Mx|Prof|Professor|Doctor|Nurse|Sir|Madam|Rev|Capt|Officer|Judge)\.?\s+')


def normalize(row, stats=None):
    """Validate one source row; returns `entities` (nine labels), `contrast` spans and metadata."""
    stats = stats if stats is not None else Counter()
    text = row.get('text')
    if not isinstance(text, str) or not text.strip():
        raise InvalidRecord('missing_text')
    valid = set()
    for span in parse_spans(row.get('spans')):
        a, b, label = span.get('start'), span.get('end'), span.get('label')
        if not isinstance(label, str):
            raise InvalidRecord('malformed_spans')
        ok = type(a) is int and type(b) is int and 0 <= a < b <= len(text) and str(span.get('text', text[a:b])) == text[a:b]
        if ok:
            valid.add((a, b, label))
        elif label in PRIMARY:
            raise InvalidRecord('invalid_primary_span')
        else:
            stats['dropped_invalid_other_spans'] += 1
    entities = []
    for a, b, label in sorted({(a, b, PRIMARY[label]) for a, b, label in valid if label in PRIMARY}):
        last = entities[-1] if entities else None
        if last and a < last['end']:
            raise InvalidRecord('overlapping_primary_spans')
        if last and label == last['label'] == 'PERSON' and text[last['end']:a].isspace():
            last['end'] = b
        else:
            entities.append({'start': a, 'end': b, 'label': label})
    contrast = []
    taken = [(e['start'], e['end']) for e in entities]
    for a, b, label in sorted({(a, b, CONTRAST[label]) for a, b, label in valid if label in CONTRAST},
                              key=lambda s: (s[0] - s[1], s)):
        if any(a < y and x < b for x, y in taken):
            stats['contrast_dropped_overlap'] += 1
            continue
        taken.append((a, b))
        contrast.append({'start': a, 'end': b, 'label': label})
    contrast.sort(key=lambda s: s['start'])
    return {'uid': row['uid'], 'group_id': group_id(text), 'text': text, 'entities': entities, 'contrast': contrast,
            'domain': row.get('domain'), 'locale': row.get('locale'), 'document_type': row.get('document_type'),
            'document_format': row.get('document_format')}


def clean_primary(text, entities, stats: Counter):
    """Declared cleaning for train/validation only; never applied to holdout."""
    cleaned = []
    for e in entities:
        value = text[e['start']:e['end']]
        if e['label'] == 'EMAIL' and '@' not in value:
            stats['clean_drop_email_without_at'] += 1
            continue
        if e['label'] == 'PHONE' and sum(c.isdigit() for c in value) < 7:
            stats['clean_drop_phone_under_7_digits'] += 1
            continue
        if e['label'] == 'PERSON':
            match = TITLE.match(value)
            if match and match.end() < len(value):
                stats['clean_strip_title'] += 1
                e = {**e, 'start': e['start'] + match.end()}
        cleaned.append(e)
    return cleaned


def clean_and_align(nlp, record, stats):
    """Train/validation only. Returns False when a primary span does not align with the tokenizer."""
    record['entities'] = clean_primary(record['text'], record['entities'], stats)
    doc = nlp.make_doc(record['text'])
    fits = lambda e: doc.char_span(e['start'], e['end'], alignment_mode='strict') is not None
    bad = [e for e in record['entities'] if not fits(e)]
    if bad:
        stats.update({f'misaligned_{e["label"]}' for e in bad})
        return False
    kept = [e for e in record['contrast'] if fits(e)]
    stats['contrast_dropped_misaligned'] += len(record['contrast']) - len(kept)
    record['contrast'] = kept
    return True


def make_doc(nlp, record, contrast=False):
    doc = nlp.make_doc(record['text'])
    spans = record['entities'] + (record['contrast'] if contrast else [])
    doc.ents = [doc.char_span(e['start'], e['end'], label=e['label'], alignment_mode='strict')
                for e in sorted(spans, key=lambda s: s['start'])]
    return doc


def write_shards(nlp, records, directory, contrast=False, shard_size=4000):
    from spacy.tokens import DocBin
    directory.mkdir(parents=True, exist_ok=True)
    for old in directory.glob('shard-*.spacy'):
        old.unlink()
    for i in range(0, len(records), shard_size):
        docbin = DocBin(store_user_data=False)
        for record in records[i:i + shard_size]:
            docbin.add(make_doc(nlp, record, contrast))
        docbin.to_disk(directory / f'shard-{i // shard_size:04d}.spacy')
    (directory / 'DONE').write_text(json.dumps({'documents': len(records), 'contrast': contrast}), encoding='utf-8')


def read_jsonl(path):
    with Path(path).open(encoding='utf-8') as f:
        return [json.loads(line) for line in f]
