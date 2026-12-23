"""Engine v5: offsets, boundary repair, language warning, masking styles, and the real model on the sample files."""
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.app.nlp import engine
from backend.app.nlp.entities import LABELS, Candidate
from backend.app.nlp.language import non_english_share
from backend.app.nlp.normalize import normalize
from backend.app.nlp.pseudonymizer import annotate, render
from backend.app.nlp.span_resolver import PRIORITY
from backend.app.schemas import EntityType
from backend.app.services.model_registry import ModelRegistry

ROOT = Path(__file__).resolve().parents[2]
VIETNAMESE = re.compile('[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]', re.I)


def model(*found):
    """Test double: marks each (value, label) at its first position."""
    return lambda text: SimpleNamespace(ents=[SimpleNamespace(start_char=text.index(v), end_char=text.index(v) + len(v), label_=l)
                                              for v, l in found if v in text])


def test_types_are_declared_once_everywhere():
    assert set(LABELS) == set(PRIORITY) == {e.value for e in EntityType}
    assert set(engine.SERVED) <= set(LABELS)


def test_decomposed_accents_keep_original_offsets():
    text = '😀 Dear Jose\u0301 Herna\u0301ndez, call 646-555-0142.'
    spans = engine.analyze(text, model(('José Hernández', 'PERSON')))
    assert [text[s.start:s.end] for s in spans] == ['Jose\u0301 Herna\u0301ndez']
    assert len(normalize(text).text) == len(text) - 2


def test_birth_date_after_its_cue_is_found_in_both_modes():
    text = 'Ann Lee was born on March 14, 1990 and hired on March 1, 2020.'
    for mode in engine.SENSITIVITY:
        found = engine.analyze(text, model(('Ann Lee', 'PERSON')), mode)
        assert [text[s.start:s.end] for s in found if s.label == 'DATE_OF_BIRTH'] == ['March 14, 1990']


def test_types_the_app_does_not_serve_are_ignored():
    text = 'Ann Lee, 2026-12-01'
    assert [s.label for s in engine.analyze(text, model(('Ann Lee', 'PERSON'), ('2026-12-01', 'DATE')))] == ['PERSON']


def test_boundary_repair_and_sign_offs():
    text = 'email:ann@b.com Phone:555.123.4567 Best, Ann'
    spans = engine.analyze(text, model(('email:ann@b.com', 'EMAIL'), ('Phone:555.123.4567', 'PHONE'), ('Best', 'PERSON'), ('Ann', 'PERSON')))
    assert [text[s.start:s.end] for s in spans] == ['ann@b.com', '555.123.4567', 'Ann']


def test_long_documents_are_read_in_pieces_with_correct_offsets():
    text = ('filler line without names\n' * 800) + 'Ann Lee signed.'
    spans = engine.analyze(text, model(('Ann Lee', 'PERSON')))
    assert len(text) > engine.CHUNK and [text[s.start:s.end] for s in spans] == ['Ann Lee']


@pytest.mark.parametrize('text,warned', [
    ('Dear José García, your appointment with Dr. Zoë Müller is on Friday.', False),
    ('Name: Nguyen Van An\nPhone: 707-859-9753\nCity: Hanoi', False),
    ('Kính gửi anh Nguyễn Văn An, vui lòng liên hệ số 0912 345 678.', True),
    ('Vui long lien he anh Nam de nhan hang vao ngay 12 thang 3', True),
    ('Gracias por su compra. El pedido llegará mañana.', True),
    ('Sehr geehrte Frau Müller, bitte senden Sie uns die Unterlagen bis Freitag.', True),
    ('12345 67890', False)])
def test_non_english_text_is_flagged(text, warned):
    assert (non_english_share(text) >= engine.NON_ENGLISH_WARNING_SHARE) is warned
    assert engine.language_warnings(text) == (['NON_ENGLISH_TEXT'] if warned else [])


VALUES = [('Ann Lee', 'PERSON', 'A. L.', 'Alex Morgan'), ('ann@b.com', 'EMAIL', 'a***@b.com', 'user1@example.com'),
          ('555-123-4567', 'PHONE', '***-***-4567', '555-0101'), ('94 Beatty Ct', 'ADDRESS', '***', '1 Example Street'),
          ('1987-05-22', 'DATE_OF_BIRTH', '1987-**-**', '1900-01-01'), ('447-62-1423', 'GOV_ID', '***-**-*423', '000-00-0001'),
          ('4532 0158 7459 1236', 'CREDIT_CARD', '**** **** **** 1236', '0000 0000 0000 0001'),
          ('2347895162', 'BANK_ACCOUNT', '*******162', '0000000001'), ('12.231.152.210', 'IP_ADDRESS', '**.***.***.210', '192.0.2.1')]


@pytest.mark.parametrize('value,label,partial,fake', VALUES)
def test_every_type_has_three_masking_styles(value, label, partial, fake):
    text = f'Value {value} end'
    spans = [Candidate(6, 6 + len(value), label, ())]
    ids = [e['id'] for e in annotate(text, spans)]
    masked = lambda style: render(text, spans, ids, style)['masked_text'][6:-4]
    assert (masked('placeholder'), masked('partial'), masked('surrogate')) == (f'[{label}_1]', partial, fake)
    assert {v[1] for v in VALUES} == set(LABELS)


def test_short_identifiers_are_fully_hidden_in_partial_style():
    spans = [Candidate(0, 3, 'BANK_ACCOUNT', ())]
    ids = [e['id'] for e in annotate('123', spans)]
    assert render('123', spans, ids, 'partial')['masked_text'] == '***'


@pytest.fixture(scope='module')
def registry():
    r = ModelRegistry()
    r.load()
    if not r.ready:
        pytest.skip('trained model not available')
    return r


@pytest.mark.parametrize('name', ['txt/01_customer_form.txt', 'txt/02_team_chat.txt', 'txt/04_rental_agreement.txt', 'txt/03_support_email.txt', 'txt/05_nothing_sensitive.txt',
                                  'txt/06_combining_accents.txt', 'txt/07_utf16.txt', 'txt/08_not_english.txt',
                                  'docx/01_employment_contract.docx', 'docx/02_tracked_changes.docx', 'pdf/01_invoice_text_layer.pdf'])
def test_real_model_on_sample_files(registry, name):
    from backend.scripts.check_samples import check
    item = json.loads((ROOT / 'data/samples/expected.json').read_text(encoding='utf-8'))['files'][name]
    result = check(registry.nlp, name, item)
    assert ('NON_ENGLISH_TEXT' in result['warnings']) is (item.get('warning') == 'NON_ENGLISH_TEXT')
    assert result.get('export') == item.get('export')
    if 'warning' not in item:
        assert result['missed'] == [] and result['extra'] == []


def test_interface_and_api_text_is_english():
    files = [p for d in ('frontend/src', 'backend/app') for p in (ROOT / d).rglob('*') if p.suffix in ('.ts', '.tsx', '.css', '.py')]
    files += [ROOT / 'frontend/index.html', ROOT / 'data/demo/examples.json', ROOT / 'reports/current/evaluation.json', ROOT / 'configs/rules.json']
    allowed = {'language.py'}  # word lists that recognise other languages
    found = {str(p.relative_to(ROOT)) for p in files if p.name not in allowed and VIETNAMESE.search(p.read_text(encoding='utf-8'))}
    assert found == set()
