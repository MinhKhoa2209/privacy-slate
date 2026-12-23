from backend.app.nlp import engine, postprocess
from backend.app.nlp.entities import Candidate

NER = ('ner:self-trained',)


def spans(text, items):
    return {(text[s.start:s.end], s.label) for s in items}


def test_typed_numbers_need_their_format_or_field_name():
    text = ('**Date of Birth:** 1987-05-22, SSN 447-62-1423. Account Number: 2347895162, card 4532 0158 7459 1236. '
            'Born on March 14, 1990. Order date: 2026-01-02, order 2347895199.')
    assert spans(text, postprocess.typed_numbers(text, [])) == {
        ('1987-05-22', 'DATE_OF_BIRTH'), ('447-62-1423', 'GOV_ID'), ('2347895162', 'BANK_ACCOUNT'),
        ('4532 0158 7459 1236', 'CREDIT_CARD'), ('March 14, 1990', 'DATE_OF_BIRTH')}


def test_typed_numbers_never_override_the_model():
    text = 'SSN 447-62-1423'
    model = [Candidate(4, 15, 'PHONE', NER)]
    assert postprocess.typed_numbers(text, model) == model


def test_propagation_skips_email_local_parts_and_short_parts():
    text = 'Ann Lee wrote to ann.lee@example.com; Lee agreed.'
    found = postprocess.propagate_names(text, [Candidate(0, 7, 'PERSON', NER)])
    assert spans(text, found) == {('Ann Lee', 'PERSON'), ('Lee', 'PERSON')}


def test_phone_rules_v3_fax_and_international():
    text = 'Fax: +33 2 41 35 82 24. Phone number +18033966611. Order 12345678.'
    found = spans(text, postprocess.phone_rules_v3(text, []))
    assert found == {('+33 2 41 35 82 24', 'PHONE'), ('+18033966611', 'PHONE')}


def test_recall_rules_only_add_spans():
    text = 'Member Name: Tumur Tumen. Tumur called 555-123-4567. Email a@b.co'
    ner = [Candidate(13, 24, 'PERSON', NER)]
    found = spans(text, engine.add_recall_rules(text, ner))
    assert spans(text, ner) <= found
    assert ('Tumur', 'PERSON') in found and ('a@b.co', 'EMAIL') in found
