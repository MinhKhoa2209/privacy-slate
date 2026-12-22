"""Scoring for v4: exact span P/R/F1 per label, document bootstrap CI and masking coverage.

Labels are scored only where the dataset annotates them: the English Nemotron sets annotate
PERSON/EMAIL/PHONE, so predictions of other labels there are counted separately, not as errors.
"""
from collections import Counter

from backend.app.nlp.span_resolver import resolve


def counts_for(record, predicted, labels):
    gold = {(e['start'], e['end'], e['label']) for e in record['entities'] if e['label'] in labels}
    found = {p for p in predicted if p[2] in labels}
    c = Counter()
    for _, _, lab in gold & found:
        c[(lab, 'tp')] += 1
    for _, _, lab in found - gold:
        c[(lab, 'fp')] += 1
    for _, _, lab in gold - found:
        c[(lab, 'fn')] += 1
    covered = 0
    for a, b, _ in gold:  # a gold entity is masked only if every character is inside some prediction
        chars = set(range(a, b))
        for x, y, _ in predicted:
            chars -= set(range(x, y))
        covered += not chars
    c[('mask', 'not_fully')] += len(gold) - covered
    c[('other', 'predicted')] += sum(1 for p in predicted if p[2] not in labels)
    return c


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None
    return p, r, f


def summarize(c, labels):
    out = {}
    for lab in list(labels) + ['micro']:
        keys = labels if lab == 'micro' else [lab]
        tp, fp, fn = (sum(c[(k, m)] for k in keys) for m in ('tp', 'fp', 'fn'))
        if lab != 'micro' and tp + fp + fn == 0:
            continue
        p, r, f = prf(tp, fp, fn)
        out[lab] = {'tp': tp, 'fp': fp, 'fn': fn, 'gold': tp + fn, 'precision': p, 'recall': r, 'f1': f}
    out['not_fully_masked'] = c[('mask', 'not_fully')]
    out['other_label_predictions'] = c[('other', 'predicted')]
    return out


def bootstrap_f1(per_doc, labels, n=1000, seed=20261222):
    """Document-level bootstrap of micro F1 (resample documents with replacement)."""
    import numpy as np
    m = np.array([[sum(c[(k, x)] for k in labels) for x in ('tp', 'fp', 'fn')] for c in per_doc], dtype=float)
    rng = np.random.default_rng(seed)
    sums = np.stack([m[rng.integers(0, len(m), len(m))].sum(axis=0) for _ in range(n)])
    tp, fp, fn = sums[:, 0], sums[:, 1], sums[:, 2]
    f1 = np.where(2 * tp + fp + fn > 0, 2 * tp / np.maximum(2 * tp + fp + fn, 1), 0.0)
    lo, hi = np.percentile(f1, [2.5, 97.5])
    return [float(lo), float(hi)]


def evaluate(records, predict, labels, bootstrap=1000):
    per_doc = []
    for r in records:
        spans, _ = resolve(r['text'], predict(r['text']))
        per_doc.append(counts_for(r, {(s.start, s.end, s.label) for s in spans}, labels))
    total = Counter()
    for c in per_doc:
        total.update(c)
    result = summarize(total, labels)
    result['documents'] = len(records)
    if bootstrap:
        result['micro']['ci95_f1'] = bootstrap_f1(per_doc, labels, bootstrap)
    return result
