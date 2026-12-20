"""Evaluation v3 (plan P0.3): exact and overlap P/R/F1/F2, masking leakage, slices,
document-level bootstrap CIs and paired bootstrap differences. Deterministic given `seed`."""
from collections import Counter
import numpy as np

from backend.benchmark import evaluate_predictions

LABELS = ('PERSON', 'EMAIL', 'PHONE')
METRIC_SEED = 20261218


def prf(tp, fp, fn, beta=1.0):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    b2 = beta * beta
    f = (1 + b2) * tp / ((1 + b2) * tp + b2 * fn + fp) if tp + fp + fn else None
    return p, r, f


def doc_counts(records, predictions):
    """Per-document exact and overlap counts: array [docs, labels+micro, 6]
    columns = exact tp, fp, fn, overlap-recall hits, overlap-precision hits, predicted."""
    out = np.zeros((len(records), len(LABELS) + 1, 6), dtype=np.int64)
    for i, (record, predicted) in enumerate(zip(records, predictions, strict=True)):
        gold = {(e['start'], e['end'], e['label']) for e in record['entities'] if e['label'] in LABELS}
        found = {tuple(p) for p in predicted if p[2] in LABELS}
        for j, label in enumerate(LABELS):
            g = {x for x in gold if x[2] == label}
            f = {x for x in found if x[2] == label}
            tp = len(g & f)
            ov_r = sum(any(a < y and x < b for x, y, _ in f) for a, b, _ in g)
            ov_p = sum(any(a < y and x < b for x, y, _ in g) for a, b, _ in f)
            out[i, j] = (tp, len(f) - tp, len(g) - tp, ov_r, ov_p, len(f))
        out[i, -1] = out[i, :-1].sum(axis=0)
    return out


def summarize_counts(c):
    """c: [labels+micro, 6] summed counts -> metrics dict."""
    result = {}
    for j, name in enumerate(LABELS + ('micro',)):
        tp, fp, fn, ov_r, ov_p, pred = (int(x) for x in c[j])
        p, r, f1 = prf(tp, fp, fn)
        _, _, f2 = prf(tp, fp, fn, beta=2.0)
        gold = tp + fn
        result[name] = {'tp': tp, 'fp': fp, 'fn': fn, 'gold': gold, 'predicted': pred,
                        'precision': p, 'recall': r, 'f1': f1, 'f2': f2,
                        'overlap_recall': ov_r / gold if gold else None,
                        'overlap_precision': ov_p / pred if pred else None}
    return result


def _metric(c, label_index, metric):
    tp, fp, fn = c[..., label_index, 0], c[..., label_index, 1], c[..., label_index, 2]
    with np.errstate(divide='ignore', invalid='ignore'):
        if metric == 'precision':
            return tp / (tp + fp)
        if metric == 'recall':
            return tp / (tp + fn)
        if metric == 'f1':
            return 2 * tp / (2 * tp + fp + fn)
        if metric == 'f2':
            return 5 * tp / (5 * tp + 4 * fn + fp)
    raise ValueError(metric)


def bootstrap(counts, n=1000, seed=METRIC_SEED, metrics=('precision', 'recall', 'f1', 'f2')):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(counts), size=(n, len(counts)))
    sums = counts[idx].sum(axis=1)  # [n, labels+micro, 6]
    out = {}
    for j, name in enumerate(LABELS + ('micro',)):
        out[name] = {}
        for m in metrics:
            values = _metric(sums, j, m)
            values = values[np.isfinite(values)]
            out[name][m] = [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))] if len(values) else None
    return out


def paired_bootstrap(counts_a, counts_b, n=1000, seed=METRIC_SEED, metrics=('f1', 'recall', 'precision', 'f2')):
    """CI of (b - a) on the same documents, resampled jointly."""
    if counts_a.shape != counts_b.shape:
        raise ValueError('Paired bootstrap needs the same documents.')
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(counts_a), size=(n, len(counts_a)))
    sa, sb = counts_a[idx].sum(axis=1), counts_b[idx].sum(axis=1)
    point_a, point_b = counts_a.sum(axis=0), counts_b.sum(axis=0)
    out = {}
    for m in metrics:
        delta = _metric(sb, -1, m) - _metric(sa, -1, m)
        delta = delta[np.isfinite(delta)]
        lo, hi = float(np.percentile(delta, 2.5)), float(np.percentile(delta, 97.5))
        out[m] = {'delta': float(_metric(point_b, -1, m) - _metric(point_a, -1, m)), 'ci95': [lo, hi],
                  'significant': bool(lo > 0 or hi < 0)}
    return out


def slices(records):
    keys = {}
    for i, r in enumerate(records):
        n = len(r['text'])
        for name, value in [('locale', r.get('locale')), ('document_format', r.get('document_format')),
                            ('has_primary_entities', bool(r['entities'])),
                            ('length', '<1k' if n < 1000 else '1k-3k' if n < 3000 else '>=3k')]:
            keys.setdefault(f'{name}={value}', []).append(i)
    return keys


def evaluate(records, predictions, bootstrap_n=1000, with_examples=False):
    predictions = [[tuple(x) for x in p] for p in predictions]  # JSON round-trips give lists
    counts = doc_counts(records, predictions)
    result = {'documents': len(records), 'matching': 'one-to-one exact start/end/label',
              **summarize_counts(counts.sum(axis=0)), 'ci95': bootstrap(counts, n=bootstrap_n),
              'slices': {k: summarize_counts(counts[v].sum(axis=0))['micro'] for k, v in slices(records).items()}}
    legacy, examples = evaluate_predictions(records, [sorted(p) for p in predictions])
    result['masking'], result['errors'] = legacy['masking'], legacy['errors']
    return (result, counts, examples) if with_examples else (result, counts)
