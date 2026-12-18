"""v3 training/validation preparation: auxiliary labels, declared train-side cleaning,
strict alignment and sharded DocBins. Holdout v3 never passes through this module."""
from collections import Counter
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUX = json.loads((ROOT / 'configs/v3/aux_mapping.json').read_text(encoding='utf-8'))
SOURCE_TO_AUX = {source: label for label, sources in AUX['labels'].items() for source in sources}
PRIMARY_LABELS = ('PERSON', 'EMAIL', 'PHONE')
TITLE = re.compile(r'^(?:Dr|Mr|Mrs|Ms|Miss|Mx|Prof|Professor|Doctor|Nurse|Sir|Madam|Rev|Capt|Officer|Judge)\.?\s+')


def overlaps(a, b):
    return a['start'] < b['end'] and b['start'] < a['end']


def aux_entities(record, stats: Counter):
    """Map validated source spans to auxiliary labels, never overlapping primary gold."""
    candidates = [{'start': s['start'], 'end': s['end'], 'label': SOURCE_TO_AUX[s['label']]}
                  for s in record['source_spans'] if s['label'] in SOURCE_TO_AUX]
    kept = []
    for span in sorted(candidates, key=lambda s: (-(s['end'] - s['start']), s['start'], s['label'])):
        if any(overlaps(span, p) for p in record['entities']):
            stats['aux_dropped_overlap_primary'] += 1
        elif any(overlaps(span, k) for k in kept):
            stats['aux_dropped_overlap_aux'] += 1
        else:
            kept.append(span)
    stats.update(f'aux_{s["label"]}' for s in kept)
    return sorted(kept, key=lambda s: (s['start'], s['end']))


def clean_primary(text, entities, stats: Counter):
    """Declared cleaning for train/validation only (plan P1.5); never applied to holdout."""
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


def align(nlp, record, stats: Counter):
    """Return the spaCy Doc tokens check; drop misaligned aux spans, reject misaligned primary."""
    doc = nlp.make_doc(record['text'])
    for e in record['entities']:
        if doc.char_span(e['start'], e['end'], alignment_mode='strict') is None:
            return None
    aligned = []
    for e in record['aux_entities']:
        if doc.char_span(e['start'], e['end'], alignment_mode='strict') is None:
            stats['aux_dropped_misaligned'] += 1
        else:
            aligned.append(e)
    record['aux_entities'] = aligned
    return doc


def make_doc(nlp, record, mode):
    doc = nlp.make_doc(record['text'])
    spans = list(record['entities']) + (list(record['aux_entities']) if mode == 'aux' else [])
    if mode == 'aux_min':
        spans = list(record['entities']) + [e for e in record['aux_entities'] if e['label'] in AUX['minimal_set']]
    doc.ents = [doc.char_span(e['start'], e['end'], label=e['label'], alignment_mode='strict')
                for e in sorted(spans, key=lambda s: s['start'])]
    return doc


def write_shards(nlp, records, mode, directory: Path, shard_size=4000):
    """Write DocBin shards; the spaCy reader in spacy_ext shuffles shards and docs per epoch."""
    from spacy.tokens import DocBin
    directory.mkdir(parents=True, exist_ok=True)
    for old in directory.glob('shard-*.spacy'):
        old.unlink()
    count = 0
    for i in range(0, len(records), shard_size):
        docbin = DocBin(store_user_data=False)
        for record in records[i:i + shard_size]:
            docbin.add(make_doc(nlp, record, mode))
            count += 1
        docbin.to_disk(directory / f'shard-{i // shard_size:04d}.spacy')
    (directory / 'DONE').write_text(json.dumps({'documents': count, 'mode': mode}), encoding='utf-8')
    return count


def read_jsonl(path: Path, limit=None):
    rows = []
    with path.open(encoding='utf-8') as f:
        for line in f:
            rows.append(json.loads(line))
            if limit is not None and len(rows) >= limit:
                break
    return rows
