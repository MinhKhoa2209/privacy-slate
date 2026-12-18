"""Train-side augmentation for E7 (plan P3.4). Deterministic; never touches validation/holdout.

One augmented copy is added for a declared fraction of training documents:
  * name swap    - every distinct PERSON string replaced by another training PERSON string;
  * name repeat  - first token of a PERSON re-mentioned in a short appended sentence;
  * phone format - PHONE digits rewritten in another common format (incl. international);
  * casing       - PERSON spans upper- or lower-cased;
  * hard negative- documents with LOC/ORG but no PERSON are duplicated (oversampling).
Copies that no longer align strictly with the tokenizer are discarded.
"""
import random

SEED = 20261218
RATES = {'name_swap': 0.12, 'name_repeat': 0.06, 'phone_format': 0.10, 'casing': 0.04, 'hard_negative': 0.05}


def _rewrite(record, replacements, suffix=''):
    """replacements: {(start, end): new_text} on primary spans. Shifts every span."""
    text, pieces, shift_points, pos = record['text'], [], [], 0
    for (a, b), new in sorted(replacements.items()):
        pieces.append(text[pos:a])
        pieces.append(new)
        shift_points.append((a, b, len(new) - (b - a)))
        pos = b
    pieces.append(text[pos:])
    new_text = ''.join(pieces) + suffix

    def move(span):
        delta = sum(d for a, b, d in shift_points if b <= span['start'])
        own = next((d for a, b, d in shift_points if a == span['start'] and b == span['end']), 0)
        return {**span, 'start': span['start'] + delta, 'end': span['end'] + delta + own}
    return {**record, 'text': new_text, 'entities': [move(e) for e in record['entities']],
            'aux_entities': [move(e) for e in record['aux_entities']]}


def _phone(value, rng):
    digits = ''.join(c for c in value if c.isdigit())
    if len(digits) == 10:
        styles = [f'({digits[:3]}) {digits[3:6]}-{digits[6:]}', f'{digits[:3]}.{digits[3:6]}.{digits[6:]}',
                  f'+1 {digits[:3]} {digits[3:6]} {digits[6:]}', f'+1{digits}', f'{digits[:3]}-{digits[3:6]}-{digits[6:]}']
    else:
        head, rest = digits[:2], digits[2:]
        groups = ' '.join(rest[i:i + 2] for i in range(0, len(rest), 2))
        styles = [f'+{head} {groups}', f'+{digits}', f'{head}-{rest}', f'+{head} {rest[:1]} {groups[2:]}'.strip()]
    styles = [s for s in styles if s != value] or [value]
    return rng.choice(styles)


def augment_records(records, nlp=None):
    import spacy
    nlp = nlp or spacy.blank('en')
    rng = random.Random(SEED)
    pool = sorted({r['text'][e['start']:e['end']] for r in records for e in r['entities']
                   if e['label'] == 'PERSON' and '\n' not in r['text'][e['start']:e['end']]})
    out = list(records)
    stats = {k: 0 for k in RATES}
    for record in records:
        people = [e for e in record['entities'] if e['label'] == 'PERSON']
        phones = [e for e in record['entities'] if e['label'] == 'PHONE']
        roll = rng.random()
        kind, edge = None, 0.0
        for name, rate in RATES.items():
            edge += rate
            if roll < edge:
                kind = name
                break
        new = None
        if kind == 'name_swap' and people:
            mapping = {}
            for e in people:
                mapping.setdefault(record['text'][e['start']:e['end']], rng.choice(pool))
            new = _rewrite(record, {(e['start'], e['end']): mapping[record['text'][e['start']:e['end']]] for e in people})
        elif kind == 'name_repeat' and people:
            first = record['text'][people[0]['start']:people[0]['end']].split()[0]
            sentence = rng.choice([' Please confirm with {} today.', ' {} will follow up.', ' Thanks again, {}.'])
            start = len(record['text']) + sentence.index('{}')
            new = _rewrite(record, {}, sentence.format(first))
            new['entities'] = new['entities'] + [{'start': start, 'end': start + len(first), 'label': 'PERSON'}]
        elif kind == 'phone_format' and phones:
            new = _rewrite(record, {(e['start'], e['end']): _phone(record['text'][e['start']:e['end']], rng) for e in phones})
        elif kind == 'casing' and people:
            upper = rng.random() < 0.5
            new = _rewrite(record, {(e['start'], e['end']): (record['text'][e['start']:e['end']].upper() if upper
                                                             else record['text'][e['start']:e['end']].lower())
                                    for e in people})
        elif kind == 'hard_negative' and not people and any(e['label'] in ('LOC', 'ORG') for e in record['aux_entities']):
            new = dict(record)
        if new is None:
            continue
        doc = nlp.make_doc(new['text'])
        spans = new['entities'] + new['aux_entities']
        if all(doc.char_span(e['start'], e['end'], alignment_mode='strict') is not None for e in spans):
            out.append({**new, 'uid': record['uid'], 'augmentation': kind})
            stats[kind] += 1
    augment_records.last_stats = stats
    return out
