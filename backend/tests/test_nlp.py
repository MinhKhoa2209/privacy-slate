import pytest
from backend.app.nlp.policies import guarded_rules
from backend.app.nlp.entities import Candidate
from backend.app.nlp.span_resolver import resolve
from backend.app.nlp.pseudonymizer import annotate, render


def test_overlap_priority_and_source_merge():
    text = 'Alice@example.com'
    spans, warnings = resolve(text, [Candidate(0, 5, 'PERSON', ('ner',)),
                                    Candidate(0, len(text), 'EMAIL', ('regex',)),
                                    Candidate(0, len(text), 'EMAIL', ('ner',))])
    assert spans == [Candidate(0, len(text), 'EMAIL', ('ner', 'regex'))]
    assert warnings == ['OVERLAPPING_CANDIDATES_RESOLVED']


def test_longest_same_type_and_invalid_span():
    spans, _ = resolve('Alice Smith', [Candidate(0, 5, 'PERSON', ()), Candidate(0, 11, 'PERSON', ())])
    assert spans[0].end == 11
    with pytest.raises(ValueError):
        resolve('Alice', [Candidate(0, 6, 'PERSON', ())])


def test_regex_keeps_original_unicode_offsets_and_avoids_bare_id_and_date():
    text = '😀 Contact alice@example.com; call +1 202-555-0147. ID 1234567890, date 2026-12-02.'
    spans, _ = resolve(text, guarded_rules(text))
    assert [(text[e.start:e.end], e.label) for e in spans] == [
        ('alice@example.com', 'EMAIL'), ('+1 202-555-0147', 'PHONE')]
    assert spans[0].start == text.index('alice@')


def test_same_normalized_value_same_placeholder_with_existing_collision():
    text = '[PERSON_1] Alice Smith and ALICE SMITH; [EMAIL_1] a@EXAMPLE.com a@example.com A@example.com'
    values = [('Alice Smith', 'PERSON'), ('ALICE SMITH', 'PERSON'),
              ('a@EXAMPLE.com', 'EMAIL'), ('a@example.com', 'EMAIL'), ('A@example.com', 'EMAIL')]
    spans = [Candidate(text.index(value), text.index(value)+len(value), label, ()) for value, label in values]
    result = annotate(text, spans)
    assert [e['placeholder'] for e in result] == ['[PERSON_2]', '[PERSON_2]', '[EMAIL_2]', '[EMAIL_2]', '[EMAIL_3]']
    assert result[0]['group_id'] == result[1]['group_id']


def test_selected_occurrence_only_preserves_every_other_character():
    text = ' 😀 Alice Smith\r\nAlice Smith\tEND  '
    first = text.index('Alice Smith')
    last = text.rindex('Alice Smith')
    spans = [Candidate(first, first+11, 'PERSON', ()), Candidate(last, last+11, 'PERSON', ())]
    metadata = annotate(text, spans)
    result = render(text, spans, [metadata[1]['id']])
    assert result['masked_text'] == ' 😀 Alice Smith\r\n[PERSON_1]\tEND  '
    assert result['replaced_occurrences'] == 1
    assert result['retained_occurrences'] == 1
    assert result['unique_replacements'] == 1
    assert render(text, spans, [])['masked_text'] == text
    assert render(text, spans, [e['id'] for e in metadata])['unique_replacements'] == 1


@pytest.mark.parametrize('ids', [['x'*20], ['x'*20, 'x'*20]])
def test_invalid_selection_rejected(ids):
    with pytest.raises(ValueError):
        render('Hello', [], ids)


def test_bad_ner_email_or_phone_does_not_crash_or_merge_unrelated_values():
    text = 'Alice Bob'
    spans = [Candidate(0, 5, 'PHONE', ()), Candidate(6, 9, 'PHONE', ())]
    assert [e['placeholder'] for e in annotate(text, spans)] == ['[PHONE_1]', '[PHONE_2]']
    assert annotate(text, [Candidate(0, 5, 'EMAIL', ())])[0]['placeholder'] == '[EMAIL_1]'
