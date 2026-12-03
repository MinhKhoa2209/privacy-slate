import pytest
from backend.data import normalize_record, parse_spans
from backend.evaluation import score_records


def source(text, spans):
    return {'uid': 'test', 'text': text, 'spans': spans}


def test_source_python_literal_and_json_are_supported_safely():
    assert parse_spans("[{'start': 0, 'end': 5, 'label': 'first_name'}]")[0]['end'] == 5
    assert parse_spans('[]') == []
    with pytest.raises((ValueError, SyntaxError)):
        parse_spans("__import__('os').getcwd()")


def test_person_parts_merge_and_unsupported_labels_stay_outside_p0():
    text = 'Alice Smith at Acme'
    row = normalize_record(source(text, [
        {'start': 0, 'end': 5, 'text': 'Alice', 'label': 'first_name'},
        {'start': 6, 'end': 11, 'text': 'Smith', 'label': 'last_name'},
        {'start': 15, 'end': 19, 'text': 'Acme', 'label': 'company_name'}]))
    assert row['text'] == text
    assert row['entities'] == [{'start': 0, 'end': 11, 'label': 'PERSON'}]


@pytest.mark.parametrize('span,reason', [
    ({'start': 0, 'end': 99, 'label': 'email'}, 'source_offset_invalid'),
    ({'start': 0, 'end': 5, 'text': 'Wrong', 'label': 'first_name'}, 'source_substring_mismatch'),
    ({'start': True, 'end': 5, 'label': 'first_name'}, 'source_offset_invalid')])
def test_invalid_annotations_are_not_silently_corrected(span, reason):
    with pytest.raises(ValueError, match=reason):
        normalize_record(source('Alice', [span]))


def test_duplicate_group_ignores_case_and_whitespace_without_changing_text():
    one = normalize_record(source('Alice  Smith', []))
    two = normalize_record(source(' ALICE\nSMITH ', []))
    assert one['group_id'] == two['group_id']
    assert two['text'] == ' ALICE\nSMITH '


def test_partial_boundary_match_is_fp_and_fn_in_exact_metric():
    rows = [{'text': 'Alice Smith', 'entities': [{'start': 0, 'end': 11, 'label': 'PERSON'}]}]
    result = score_records(rows, lambda text: [(0, 5, 'PERSON')])
    assert result['PERSON']['tp'] == 0
    assert result['PERSON']['fp'] == result['PERSON']['fn'] == 1
    assert result['micro']['f1'] == 0
    assert result['EMAIL']['f1'] is None
