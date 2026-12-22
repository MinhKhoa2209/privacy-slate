from pathlib import Path

import pytest

from backend.app.documents import ExtractionError, extract

FIXTURES = Path(__file__).parent / 'fixtures/documents'


def read(name):
    return (FIXTURES / name).read_bytes()


def test_docx_keeps_paragraphs_tables_and_header_in_order():
    result = extract(read('sample.docx'))
    assert result['kind'] == 'docx'
    assert result['text'].startswith('Hợp đồng dịch vụ\n\nBên A: ông Nguyễn Văn An')
    assert 'Họ tên | Trần Thị Bích Ngọc\nCCCD | 079203001234' in result['text']
    assert [s['label'] for s in result['segments']] == ['Đoạn 1', 'Đoạn 2', 'Bảng 1', 'Header']
    for s in result['segments']:
        assert result['text'][s['start']:s['end']].strip()


def test_pdf_text_layer_by_page():
    result = extract(read('sample.pdf'))
    assert result['kind'] == 'pdf' and result['pages'] == 1
    assert 'Nguyễn Văn An' in result['text'] and result['segments'][0]['label'] == 'Trang 1'
    assert result['warnings'] == []


def test_pdf_with_detached_diacritics_is_flagged():
    assert 'DIACRITICS_DETACHED' in extract(read('detached_marks.pdf'))['warnings']


@pytest.mark.parametrize('name,code', [('blank.pdf', 'NO_TEXT_LAYER'), ('locked.pdf', 'PASSWORD_PROTECTED')])
def test_pdf_errors(name, code):
    with pytest.raises(ExtractionError) as error:
        extract(read(name))
    assert error.value.code == code


@pytest.mark.parametrize('data,code', [
    (b'', 'EMPTY_FILE'), (b'%PDF-1.4 garbage', 'CORRUPTED'), (b'PK\x03\x04broken', 'CORRUPTED'),
    ('Café'.encode('cp1258'), 'UNSUPPORTED_ENCODING'), (b'\xd0\xcf\x11\xe0legacy', 'LEGACY_DOC'),
    (b'\x00\x01binary', 'UNSUPPORTED_TYPE'), (b'x' * (10 * 1024 * 1024 + 1), 'FILE_TOO_LARGE')])
def test_unreadable_inputs(data, code):
    with pytest.raises(ExtractionError) as error:
        extract(data)
    assert error.value.code == code


def test_txt_with_bom_crlf_and_utf16():
    assert extract('\ufeffXin chào\r\nAnh An'.encode('utf-8'))['text'] == 'Xin chào\nAnh An'
    assert extract('Xin chào'.encode('utf-16'))['text'] == 'Xin chào'


def test_extract_endpoint_returns_text_and_errors_without_content(client):
    ok = client.post('/api/v1/extract', content=read('sample.docx'))
    assert ok.status_code == 200 and ok.json()['kind'] == 'docx'
    locked = client.post('/api/v1/extract', content=read('locked.pdf'))
    assert locked.status_code == 422 and locked.json() == {'error': {'code': 'PASSWORD_PROTECTED'}}
    assert client.post('/api/v1/extract', content=b'x' * (11 * 1024 * 1024)).status_code == 413
