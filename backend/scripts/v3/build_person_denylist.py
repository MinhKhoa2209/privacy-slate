"""Capitalised single tokens that are frequent in v3 *train* text but never part of a gold PERSON
(plan P4.5). Built from train only; used to veto single-token NER PERSON predictions."""
from _bootstrap import ROOT
from collections import Counter
import json
import re

from backend.v3.prepare import read_jsonl

MIN_COUNT = 30


def main():
    rows = read_jsonl(ROOT / 'data/benchmark/v3/train.jsonl')
    person_tokens, counts = set(), Counter()
    for r in rows:
        for e in r['entities']:
            if e['label'] == 'PERSON':
                person_tokens.update(re.findall(r"[A-Za-z][\w'\-]*", r['text'][e['start']:e['end']]))
        counts.update(re.findall(r"\b[A-Z][a-z][\w'\-]+\b", r['text']))
    tokens = sorted(t for t, c in counts.items() if c >= MIN_COUNT and t not in person_tokens)
    out = {'version': 'person-denylist-v1', 'source': 'data/benchmark/v3/train.jsonl (train only)',
           'rule': f'capitalised token seen >= {MIN_COUNT} times in train, never inside a gold PERSON span',
           'count': len(tokens), 'tokens': tokens}
    (ROOT / 'configs/v3/person_denylist.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(len(tokens), tokens[:40])


if __name__ == '__main__':
    main()
