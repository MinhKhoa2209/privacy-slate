from collections import Counter

import pytest

from backend.v5.data import normalize
from backend.v5.records import InvalidRecord, NearDuplicateIndex


def row(text, spans):
    return {'uid': 'u1', 'text': text, 'spans': repr(spans)}


def test_fax_maps_to_phone_and_names_merge():
    text = 'Ann Lee, fax 555-123-4567'
    spans = [{'start': 0, 'end': 3, 'label': 'first_name', 'text': 'Ann'},
             {'start': 4, 'end': 7, 'label': 'last_name', 'text': 'Lee'},
             {'start': 13, 'end': 25, 'label': 'fax_number', 'text': '555-123-4567'}]
    record = normalize(row(text, spans))
    assert record['entities'] == [{'start': 0, 'end': 7, 'label': 'PERSON'}, {'start': 13, 'end': 25, 'label': 'PHONE'}]


def test_invalid_non_primary_span_is_dropped_not_fatal():
    text = 'Ann lives in Paris'
    spans = [{'start': 0, 'end': 3, 'label': 'first_name', 'text': 'Ann'},
             {'start': 13, 'end': 18, 'label': 'city', 'text': 'London'}]
    stats = Counter()
    record = normalize(row(text, spans), stats)
    assert stats['dropped_invalid_other_spans'] == 1
    assert record['entities'] == [{'start': 0, 'end': 3, 'label': 'PERSON'}]


@pytest.mark.parametrize('spans, reason', [
    ([{'start': 0, 'end': 3, 'label': 'email', 'text': 'xyz'}], 'invalid_primary_span'),
    ([{'start': 0, 'end': 99, 'label': 'phone_number'}], 'invalid_primary_span'),
    ([{'start': 0, 'end': 7, 'label': 'first_name'}, {'start': 4, 'end': 7, 'label': 'last_name'}],
     'overlapping_primary_spans'),
])
def test_invalid_primary_spans_exclude_record(spans, reason):
    with pytest.raises(InvalidRecord, match=reason):
        normalize(row('Ann Lee here', spans))


def test_title_is_not_stripped_from_source_gold():
    text = 'Dr. Smith'
    record = normalize(row(text, [{'start': 0, 'end': 9, 'label': 'last_name', 'text': text}]))
    assert record['entities'] == [{'start': 0, 'end': 9, 'label': 'PERSON'}]


def test_near_duplicate_index_is_deterministic_and_thresholded():
    base = ' '.join(f'word{i}' for i in range(60))
    index = NearDuplicateIndex()
    index.add(base, 'ref')
    near = base.replace('word59', 'other59')  # 55 of 57 shingles shared
    far = ' '.join(f'token{i}' for i in range(60))
    assert index.best_match(near)[1] == 'ref'
    assert index.best_match(far) is None
    assert NearDuplicateIndex().shingles(base).tolist() == index.shingles(base).tolist()
