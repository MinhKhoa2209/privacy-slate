"""Exact-span, masking-coverage and error diagnostics for a frozen benchmark.

Coverage measures remaining original character positions, not searching raw
strings in rendered output. It is not a guarantee of anonymization.
"""
from collections import Counter
from .evaluation import LABELS, summarize


def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def union_length(intervals):
    end, total = -1, 0
    for start, stop in sorted(intervals):
        total += max(0, stop - max(start, end))
        end = max(end, stop)
    return total


def uncovered(start, end, predictions):
    return end-start-union_length([(max(start, a), min(end, b))
                                  for a, b, _ in predictions if overlap((start, end), (a, b))])


def evaluate_predictions(records, predictions, max_examples_per_category=4):
    counts, diagnostics, remaining = Counter(), Counter(), Counter()
    masking = Counter()
    examples, example_counts = [], Counter()
    if len(records) != len(predictions):
        raise ValueError('One prediction list is required per document.')
    for record, predicted in zip(records, predictions, strict=True):
        text = record['text']
        gold = {(e['start'], e['end'], e['label']) for e in record['entities']}
        found = set(predicted)
        if any(label not in LABELS or not 0 <= a < b <= len(text) for a, b, label in found):
            raise ValueError('Invalid prediction span.')
        ordered = sorted(found)
        if any(a[1] > b[0] for a, b in zip(ordered, ordered[1:])):
            raise ValueError('Resolve overlapping predictions before scoring.')
        for _, _, label in gold & found:
            counts[(label, 'tp')] += 1
        for _, _, label in found-gold:
            counts[(label, 'fp')] += 1
        for _, _, label in gold-found:
            counts[(label, 'fn')] += 1

        def save(category, span, related):
            label = span[2]
            key = (category, label)
            if example_counts[key] >= max_examples_per_category:
                return
            example_counts[key] += 1
            a, b, _ = span
            lo, hi = max(0, a-80), min(len(text), b+80)
            examples.append({'category': category, 'label': label, 'uid': record['uid'],
                             'offset_unit': 'unicode_code_point', 'context_start': lo,
                             'context': text[lo:hi], 'start': a, 'end': b, 'value': text[a:b],
                             'related': [{'start': x, 'end': y, 'label': lab, 'value': text[x:y]}
                                         for x, y, lab in sorted(related)]})

        # FN categories are exclusive: exact boundary/wrong type; boundary;
        # or completely missed. FP is separate and may describe the same case.
        for span in sorted(gold-found):
            a, b, label = span
            nearby = [candidate for candidate in found if overlap(span, candidate)]
            if any(x == a and y == b and lab != label for x, y, lab in nearby):
                category = 'wrong_label'
            elif nearby:
                category = 'boundary_error'
            else:
                category = 'missed_entity'
            diagnostics[(label, category)] += 1
            save(category, span, nearby)
        for span in sorted(found-gold):
            nearby = [candidate for candidate in gold if overlap(span, candidate)]
            diagnostics[(span[2], 'false_positive')] += 1
            save('false_positive', span, nearby)

        missed_here = [(a, b, label) for a, b, label in gold if uncovered(a, b, found) > 0]
        masking['gold_entities'] += len(gold)
        masking['gold_entities_not_fully_masked'] += len(missed_here)
        masking['gold_characters_left_original'] += sum(uncovered(a, b, found) for a, b, _ in gold)
        masking['documents_with_gold'] += bool(gold)
        masking['documents_with_remaining_gold'] += bool(missed_here)
        for _, _, label in missed_here:
            remaining[label] += 1
        masking['predicted_spans_without_gold_overlap'] += sum(
            not any(overlap(pred, actual) for actual in gold) for pred in found)
        predicted_length = sum(b-a for a, b, _ in found)
        covered_gold = sum(b-a-uncovered(a, b, found) for a, b, _ in gold)
        masking['non_gold_characters_selected'] += predicted_length-covered_gold
    documents = len(records)
    masked = {key: masking[key] for key in [
        'gold_entities', 'gold_entities_not_fully_masked', 'gold_characters_left_original',
        'documents_with_gold', 'documents_with_remaining_gold',
        'predicted_spans_without_gold_overlap', 'non_gold_characters_selected']}
    masked.update({
        'gold_entities_not_fully_masked_rate': masking['gold_entities_not_fully_masked']/masking['gold_entities'] if masking['gold_entities'] else None,
        'documents_with_remaining_gold_rate_all_documents': masking['documents_with_remaining_gold']/documents if documents else None,
        'documents_with_remaining_gold_rate_documents_with_gold': masking['documents_with_remaining_gold']/masking['documents_with_gold'] if masking['documents_with_gold'] else None,
        'remaining_gold_by_label': {label: remaining[label] for label in LABELS},
        'selection': 'all resolved predicted spans; label-independent character coverage',
        'scope': 'annotated PERSON/EMAIL/PHONE only; not a privacy guarantee',
    })
    result = {'documents': documents, 'matching': 'one-to-one exact start/end/label',
              **summarize(counts), 'masking': masked,
              'errors': {label: {category: diagnostics[(label, category)] for category in [
                  'missed_entity', 'boundary_error', 'wrong_label', 'false_positive']} for label in LABELS}}
    return result, examples
