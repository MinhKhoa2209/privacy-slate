import io
import json
import zipfile
from pathlib import Path

import docx
import pytest

from backend.app.documents import extract, tesseract

FIXTURES = Path(__file__).parent / 'fixtures/documents'


def read(name):
    return (FIXTURES / name).read_bytes()


def sample_docx():
    document = docx.Document()
    document.core_properties.author = 'Zoë Ann Müller'
    document.core_properties.title = 'File of Zoë Ann Müller'
    paragraph = document.add_paragraph('Signed by: ')
    paragraph.add_run('Zoë ').bold = True
    paragraph.add_run('Ann Müller')
    paragraph.add_run(', phone 212-555-0147.')
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = 'Email'
    table.cell(0, 1).text = 'zoe.muller@example.com'
    document.sections[0].header.paragraphs[0].text = 'Copy for Zoë Ann Müller'
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def spans_for(text, values):
    result = []
    for value, label in values:
        start = 0
        while (start := text.find(value, start)) >= 0:
            result.append({'start': start, 'end': start + len(value), 'label': label})
            start += len(value)
    return sorted(result, key=lambda s: s['start'])


def export(client, data, values, style='placeholder'):
    text = client.post('/api/v1/extract', content=data).json()['text']
    annotated = client.post('/api/v1/annotate', json={'text': text, 'document_hash': __import__('hashlib').sha256(text.encode()).hexdigest(),
                                                       'spans': spans_for(text, values)}).json()
    header = json.dumps({'text': text, 'document_hash': annotated['document_hash'], 'style': style,
                         'spans': [{k: s[k] for k in ('id', 'start', 'end', 'label')} for s in annotated['spans']],
                         'selected_ids': [s['id'] for s in annotated['spans']]}).encode()
    return client.post('/api/v1/export', content=len(header).to_bytes(4, 'big') + header + data)


VALUES = [('Zoë Ann Müller', 'PERSON'), ('212-555-0147', 'PHONE'), ('zoe.muller@example.com', 'EMAIL')]


def test_docx_export_replaces_across_runs_tables_headers_and_clears_properties(client):
    response = export(client, sample_docx(), VALUES)
    assert response.status_code == 200, response.text
    assert int(response.headers['x-replaced-occurrences']) >= 4
    masked = docx.Document(io.BytesIO(response.content))
    assert masked.core_properties.author == '' and masked.core_properties.title == ''
    text = extract(response.content)['text']
    assert 'Zoë Ann Müller' not in text and '212-555-0147' not in text and 'muller@example' not in text
    assert 'Signed by: [PERSON_1], phone [PHONE_1].' in text
    assert 'Copy for [PERSON_1]' in text
    assert masked.paragraphs[0].runs[1].bold  # formatting of the first run of the name is kept


def test_docx_export_refuses_tracked_changes(client):
    data = sample_docx()
    source = zipfile.ZipFile(io.BytesIO(data))
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as target:
        for info in source.infolist():
            content = source.read(info.filename)
            if info.filename == 'word/document.xml':
                content = content.replace(b'<w:r>', b'<w:ins w:id="1" w:author="x"><w:r><w:t>old</w:t></w:r></w:ins><w:r>', 1)
            target.writestr(info, content)
    response = export(client, output.getvalue(), VALUES)
    assert response.status_code == 422 and response.json()['error']['code'] == 'TRACKED_CHANGES'


def test_export_rejects_a_file_that_does_not_match_the_reviewed_text(client):
    text = client.post('/api/v1/extract', content=sample_docx()).json()['text'] + ' '
    header = json.dumps({'text': text, 'document_hash': 'a' * 64, 'spans': [], 'selected_ids': []}).encode()
    response = client.post('/api/v1/export', content=len(header).to_bytes(4, 'big') + header + sample_docx())
    assert response.status_code == 409 and response.json()['error']['code'] == 'FILE_DOES_NOT_MATCH_TEXT'
    assert client.post('/api/v1/export', content=b'\x00\x00').status_code == 422
    plain = 'Zoë Ann Müller'.encode()
    header = json.dumps({'text': 'x', 'document_hash': 'a' * 64, 'spans': [], 'selected_ids': []}).encode()
    response = client.post('/api/v1/export', content=len(header).to_bytes(4, 'big') + header + plain)
    assert response.json()['error']['code'] == 'EXPORT_NEEDS_DOCX_OR_PDF'


def test_pdf_export_is_image_only_with_values_painted_out(client):
    response = export(client, read('sample.pdf'), [('Anna Whitfield', 'PERSON')])
    assert response.status_code == 200, response.text
    assert response.content.startswith(b'%PDF-') and int(response.headers['x-replaced-occurrences']) >= 1
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(response.content))
    assert len(reader.pages) == 1 and not (reader.pages[0].extract_text() or '').strip()


def scanned_pdf():
    import pypdfium2 as pdfium
    page = pdfium.PdfDocument(read('sample.pdf'))[0]
    image = page.render(scale=200 / 72).to_pil().convert('RGB')
    buffer = io.BytesIO()
    image.save(buffer, 'PDF', resolution=200)
    return buffer.getvalue()


@pytest.mark.skipif(tesseract() is None, reason='Tesseract is optional and not installed here')
def test_scanned_pdf_is_read_with_ocr():
    result = extract(scanned_pdf())
    assert 'OCR_USED' in result['warnings']
    assert 'Whitfield' in result['text']


@pytest.mark.skipif(tesseract() is None, reason='Tesseract is optional and not installed here')
def test_rotated_scan_is_turned_upright_before_ocr():
    import pypdfium2 as pdfium
    page = pdfium.PdfDocument(read('sample.pdf'))[0]
    image = page.render(scale=200 / 72).to_pil().convert('RGB').rotate(90, expand=True)
    buffer = io.BytesIO()
    image.save(buffer, 'PDF', resolution=200)
    result = extract(buffer.getvalue())
    assert 'OCR_USED' in result['warnings'] and 'Whitfield' in result['text']
