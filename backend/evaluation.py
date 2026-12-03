from collections import Counter

LABELS = ['PERSON', 'EMAIL', 'PHONE']


def summarize(counts):
    def row(tp, fp, fn):
        return {'tp': tp, 'fp': fp, 'fn': fn, 'gold': tp+fn, 'predicted': tp+fp,
                'precision': tp/(tp+fp) if tp+fp else None,
                'recall': tp/(tp+fn) if tp+fn else None,
                'f1': 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None}
    results = {label: row(counts[(label, 'tp')], counts[(label, 'fp')], counts[(label, 'fn')]) for label in LABELS}
    results['micro'] = row(*(sum(counts[(label, metric)] for label in LABELS) for metric in ['tp', 'fp', 'fn']))
    return results


def score_records(records, predict):
    counts = Counter()
    documents = 0
    for record in records:
        documents += 1
        gold = {(e['start'], e['end'], e['label']) for e in record['entities']}
        found = set(predict(record['text']))
        for _, _, label in gold & found:
            counts[(label, 'tp')] += 1
        for _, _, label in found-gold:
            counts[(label, 'fp')] += 1
        for _, _, label in gold-found:
            counts[(label, 'fn')] += 1
    return {'documents': documents, 'matching': 'one-to-one exact start/end/label', **summarize(counts)}
