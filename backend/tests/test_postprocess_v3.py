from backend.app.nlp import engine, postprocess
from backend.app.nlp.entities import Candidate

NER = ('ner:self-trained',)


def spans(text, items):
    return {(text[s.start:s.end], s.label) for s in items}


def test_field_cue_and_propagation():
    text = 'Member Name: Tumur Tumen\nNotes: Tumur had a great workout.'
    found = postprocess.field_cues(text, [])
    assert spans(text, found) == {('Tumur Tumen', 'PERSON')}
    found = postprocess.propagate_names(text, found)
    assert ('Tumur', 'PERSON') in spans(text, found)


def test_propagation_skips_email_local_parts_and_short_parts():
    text = 'Ann Lee wrote to ann.lee@example.com; Lee agreed.'
    found = postprocess.propagate_names(text, [Candidate(0, 7, 'PERSON', NER)])
    assert spans(text, found) == {('Ann Lee', 'PERSON'), ('Lee', 'PERSON')}


def test_titles_punctuation_and_denylist():
    text = 'Dr. Smith, Tomorrow.'
    out = postprocess.strip_titles(text, [Candidate(0, 9, 'PERSON', NER)])
    assert spans(text, out) == {('Smith', 'PERSON')}
    out = postprocess.trim_punct(text, [Candidate(4, 10, 'PERSON', NER)])
    assert spans(text, out) == {('Smith', 'PERSON')}
    out = postprocess.apply_denylist(text, [Candidate(11, 19, 'PERSON', NER)])
    assert out == []  # 'Tomorrow' is a frequent non-name in train


def test_phone_rules_v3_fax_and_international():
    text = 'Fax: +33 2 41 35 82 24. Phone number +18033966611. Order 12345678.'
    found = spans(text, postprocess.phone_rules_v3(text, []))
    assert found == {('+33 2 41 35 82 24', 'PHONE'), ('+18033966611', 'PHONE')}


def test_sensitivity_modes_are_ordered():
    text = 'Member Name: Tumur Tumen. Tumur called 555-123-4567. Email a@b.co'
    ner = [Candidate(13, 24, 'PERSON', NER)]
    get = lambda mode: spans(text, engine.prediction_candidates(text, ner, sensitivity=mode))
    precision, balanced, recall = get('precision'), get('balanced'), get('recall')
    assert precision <= balanced <= recall
    assert ('Tumur', 'PERSON') in recall and ('a@b.co', 'EMAIL') in recall
    assert ('Tumur Tumen', 'PERSON') in precision
