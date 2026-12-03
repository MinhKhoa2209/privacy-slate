import pytest
from backend.benchmark import evaluate_predictions
from backend.evaluation import score_records


def row(text, entities):
    return {'uid': 'synthetic-test', 'text': text,
            'entities': [{'start': a, 'end': b, 'label': label} for a, b, label in entities]}


def test_partial_masking_leaves_gold_characters_and_counts_boundary_error():
    records = [row('Alice Smith', [(0, 11, 'PERSON')])]
    metrics, examples = evaluate_predictions(records, [[(0, 5, 'PERSON')]])
    assert metrics['PERSON']['fp'] == metrics['PERSON']['fn'] == 1
    assert metrics['masking']['gold_characters_left_original'] == 6
    assert metrics['masking']['gold_entities_not_fully_masked'] == 1
    assert metrics['errors']['PERSON']['boundary_error'] == 1
    assert examples[0]['category'] == 'boundary_error'


def test_wrong_label_can_cover_characters_but_fails_exact_metric():
    records = [row('Alice', [(0, 5, 'PERSON')])]
    metrics, _ = evaluate_predictions(records, [[(0, 5, 'EMAIL')]])
    assert metrics['micro']['f1'] == 0
    assert metrics['errors']['PERSON']['wrong_label'] == 1
    assert metrics['masking']['gold_entities_not_fully_masked'] == 0


def test_two_nonoverlapping_predictions_can_fully_cover_one_gold_span():
    records = [row('Alice', [(0, 5, 'PERSON')])]
    metrics, _ = evaluate_predictions(records, [[(0, 2, 'PERSON'), (2, 5, 'PERSON')]])
    assert metrics['micro']['f1'] == 0
    assert metrics['masking']['gold_entities_not_fully_masked'] == 0


def test_overmasking_and_original_text_metrics_are_separate_from_f1():
    records = [row('Alice works', [(0, 5, 'PERSON')]), row('hello', [])]
    predictions = [[(0, 11, 'PERSON')], [(0, 5, 'PERSON')]]
    metrics, _ = evaluate_predictions(records, predictions)
    assert metrics['masking']['non_gold_characters_selected'] == 11
    assert metrics['masking']['predicted_spans_without_gold_overlap'] == 1
    assert metrics['masking']['documents_with_remaining_gold'] == 0
    old = score_records(records, lambda text: predictions[0] if text == 'Alice works' else predictions[1])
    assert metrics['micro'] == old['micro']


def test_missing_entity_zero_denominators_and_unicode_context():
    records = [row('😀 Alice', [(2, 7, 'PERSON')]), row('nothing', [])]
    metrics, examples = evaluate_predictions(records, [[], []])
    assert metrics['masking']['documents_with_remaining_gold_rate_all_documents'] == 0.5
    assert metrics['masking']['documents_with_remaining_gold_rate_documents_with_gold'] == 1
    assert metrics['EMAIL']['f1'] is None
    assert examples[0]['value'] == 'Alice'


def test_invalid_predictions_or_missing_documents_fail_fast():
    records = [row('Alice', [])]
    with pytest.raises(ValueError):
        evaluate_predictions(records, [])
    with pytest.raises(ValueError):
        evaluate_predictions(records, [[(0, 99, 'PERSON')]])
    with pytest.raises(ValueError):
        evaluate_predictions(records, [[(0, 3, 'PERSON'), (2, 5, 'EMAIL')]])
