"""v3 model against v5 on the same holdout v5 documents, for the three types both models know.

  python backend/scripts/v5/compare_v3.py PATH_TO_V3_MODEL     # model-best from tag v4.2.1-bilingual

Both sides are raw model output. The v3 word vectors were trained on unlabelled text that included these
documents, so any bias favours v3.
"""
from _bootstrap import ROOT
from collections import Counter
import json
import sys

import numpy as np
import spacy

import backend.v5.spacy_ext  # noqa: F401
from backend.artifacts import checkpoint_hash
from backend.v5.scoring import counts_for, summarize
from backend.v5.data import read_jsonl

OLD = ('PERSON', 'EMAIL', 'PHONE')


def main():
    records = read_jsonl(ROOT / 'data/benchmark/v5/holdout.jsonl')
    counts, result = {}, {'dataset': 'holdout v5', 'documents': len(records), 'labels': OLD, 'models': {}}
    from pathlib import Path
    for name, path in (('v3', Path(sys.argv[1])), ('v5', ROOT / 'artifacts/ner/model-best')):
        nlp = spacy.load(path)
        counts[name] = [counts_for(r, {(e.start_char, e.end_char, e.label_) for e in d.ents if e.label_ in OLD}, OLD)
                        for r, d in zip(records, nlp.pipe((r['text'] for r in records), batch_size=64))]
        result['models'][name] = {'checkpoint_sha256': checkpoint_hash(path), **summarize(sum(counts[name], Counter()), OLD)}
    m = {k: np.array([[sum(c[(l, x)] for l in OLD) for x in ('tp', 'fp', 'fn')] for c in v], float) for k, v in counts.items()}
    f1 = lambda s: 2 * s[0] / (2 * s[0] + s[1] + s[2])
    rng, deltas = np.random.default_rng(20261224), []
    for _ in range(1000):
        i = rng.integers(0, len(records), len(records))
        deltas.append(f1(m['v5'][i].sum(0)) - f1(m['v3'][i].sum(0)))
    result['paired_f1_v5_minus_v3'] = {'delta': f1(m['v5'].sum(0)) - f1(m['v3'].sum(0)),
                                       'ci95': [float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))]}
    (ROOT / 'reports/v5/comparison_v3.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    print({k: {l: round(v[l]['f1'], 4) for l in (*OLD, 'micro')} for k, v in result['models'].items()}, result['paired_f1_v5_minus_v3'])


if __name__ == '__main__':
    main()
