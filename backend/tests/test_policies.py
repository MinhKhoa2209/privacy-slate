import pytest
from backend.app.nlp.entities import Candidate
from backend.app.nlp.engine import detect
from backend.app.nlp.policies import valid_phone
from backend.app.nlp.span_resolver import resolve


@pytest.mark.parametrize('value', ['192.168.1.10','2026-12-03','123-45-6789','ftp://files.example.com','call support'])
def test_phone_guard_rejects_non_phone_formats(value):
    assert not valid_phone(value)


def test_context_rules_accept_phone_and_preserve_unicode_offsets():
    text = '😀 Phone number, 9834 8792. IP 192.168.1.10; account 1234-5678-9012.'
    spans,_ = resolve(text, detect(text, mode='regex'))
    assert [(text[e.start:e.end],e.label) for e in spans] == [('9834 8792','PHONE')]


def test_invalid_ner_email_does_not_override_phone_rule():
    from backend.app.nlp.policies import combine
    text='Call us at 0247986651.'
    start=text.index('024')
    spans,_=resolve(text,combine(text,[Candidate(start,start+10,'EMAIL',('ner:self-trained',))],'phone_context'))
    assert [(e.label,text[e.start:e.end]) for e in spans] == [('PHONE','0247986651')]


def test_source_hashes_ignore_dot_dot_import_path_alias(monkeypatch):
    from backend.app.nlp import engine
    expected = engine.source_hashes()
    monkeypatch.setattr(engine, '__file__', str(engine.ROOT/'frontend/../backend/app/nlp/engine.py'))
    assert engine.source_hashes() == expected
