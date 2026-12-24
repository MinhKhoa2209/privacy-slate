"""Score one trained run on validation v5 (NER output only, nine labels) and write result.json."""
from _bootstrap import ROOT
import argparse
from collections import Counter
import json
from pathlib import Path

import spacy

import backend.v5.spacy_ext  # noqa: F401  (scorers and readers named in the checkpoint config)
from backend.v5.scoring import bootstrap_f1, counts_for, summarize
from backend.v5.data import LABELS, read_jsonl


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    p.add_argument('--seconds', type=int, default=0)
    args = p.parse_args()
    spacy.prefer_gpu()
    nlp = spacy.load(args.run / 'model-best')
    records = read_jsonl(ROOT / 'data/benchmark/v5/validation.jsonl')
    counts = [counts_for(r, {(e.start_char, e.end_char, e.label_) for e in doc.ents if e.label_ in LABELS}, LABELS)
              for r, doc in zip(records, nlp.pipe((r['text'] for r in records), batch_size=64))]
    result = summarize(sum(counts, Counter()), LABELS)
    result['documents'] = len(records)
    result['micro']['ci95_f1'] = bootstrap_f1(counts, LABELS)
    result.update(train_seconds=args.seconds, labels_in_model=sorted(nlp.get_pipe('ner').labels))
    (args.run / 'result.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k]['f1'] for k in (*LABELS, 'micro') if k in result}))


if __name__ == '__main__':
    main()
