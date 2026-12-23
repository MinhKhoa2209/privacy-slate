"""Text extraction for uploaded documents (TXT, DOCX, PDF; scanned PDFs through optional OCR).

Everything happens in memory: no temporary files, no logging of names or content. The
result is plain text plus segments (page, paragraph, table) so a span can be located.
Masking applies to this extracted text; the original file is never modified.
"""
import io
import logging
import os
import shutil
import re
import unicodedata
import zipfile

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 50
MAX_CHARACTERS = 200_000
MAX_UNZIPPED = 100 * 1024 * 1024
MAX_OCR_PAGES = 20
OCR_DPI = 300
WINDOWS_TESSERACT = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
logging.getLogger('pypdf').setLevel(logging.ERROR)  # its warnings would only add noise to server logs
DETACHED = set('ảạằắẳẵặầấẩẫậẻẽẹềếểễệỉĩịỏọồốổỗộờớởỡợủũụừứửữựỳỷỹỵ')
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')


class ExtractionError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def sniff(data: bytes) -> str:
    if data.startswith(b'%PDF-'):
        return 'pdf'
    if data.startswith(b'\xd0\xcf\x11\xe0'):  # OLE: legacy .doc or a password-protected Office file
        raise ExtractionError('PASSWORD_PROTECTED' if 'EncryptedPackage'.encode('utf-16-le') in data else 'LEGACY_DOC')
    if data.startswith(b'PK\x03\x04'):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = set(z.namelist())
                if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED:
                    raise ExtractionError('FILE_TOO_LARGE')
        except zipfile.BadZipFile:
            raise ExtractionError('CORRUPTED') from None
        if 'word/document.xml' in names:
            return 'docx'
        raise ExtractionError('UNSUPPORTED_TYPE')
    return 'txt'


def _clean(text):
    return unicodedata.normalize('NFC', CONTROL.sub('', text.replace('\r\n', '\n').replace('\r', '\n')))


class _Builder:
    def __init__(self):
        self.parts, self.segments, self.length = [], [], 0

    def add(self, text, kind, label):
        text = _clean(text).strip('\n')
        if not text.strip():
            return
        if self.parts:
            self.parts.append('\n\n')
            self.length += 2
        start = self.length
        self.parts.append(text)
        self.length += len(text)
        if self.length > MAX_CHARACTERS:
            raise ExtractionError('TOO_MANY_CHARACTERS')
        self.segments.append({'start': start, 'end': self.length, 'kind': kind, 'label': label})

    def text(self):
        return ''.join(self.parts)


def extract_txt(data):
    if data.startswith(b'\xef\xbb\xbf'):
        text = data[3:].decode('utf-8', errors='strict')
    elif data.startswith((b'\xff\xfe', b'\xfe\xff')):
        text = data.decode('utf-16')
    else:
        if b'\x00' in data[:4096]:
            raise ExtractionError('UNSUPPORTED_TYPE')
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            raise ExtractionError('UNSUPPORTED_ENCODING') from None
    b = _Builder()
    for i, para in enumerate(re.split(r'\n\s*\n', _clean(text)), start=1):
        b.add(para, 'paragraph', f'Đoạn {i}')
    return b, 0, []


def extract_docx(data):
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception:
        raise ExtractionError('CORRUPTED') from None
    b, warnings = _Builder(), []
    para_n = table_n = 0
    for child in document.element.body.iterchildren():
        tag = child.tag.rsplit('}', 1)[-1]
        if tag == 'p':
            para_n += 1
            b.add(Paragraph(child, document).text, 'paragraph', f'Đoạn {para_n}')
        elif tag == 'tbl':
            table_n += 1
            rows = []
            for row in Table(child, document).rows:
                cells, seen = [], set()
                for cell in row.cells:  # merged cells repeat; keep each once
                    if id(cell._tc) not in seen:
                        seen.add(id(cell._tc))
                        cells.append(cell.text.strip())
                rows.append(' | '.join(cells))
            b.add('\n'.join(rows), 'table', f'Bảng {table_n}')
    seen = set()
    for section in document.sections:
        for part, kind, label in ((section.header, 'header', 'Header'), (section.footer, 'footer', 'Footer')):
            text = '\n'.join(p.text for p in part.paragraphs).strip()
            if text and text not in seen:
                seen.add(text)
                b.add(text, kind, label)
    xml = document.element.xml
    if 'txbxContent' in xml:
        warnings.append('TEXT_BOXES_SKIPPED')
    return b, 0, warnings


def tesseract():
    """Path of a local Tesseract binary, or None. OCR is optional and never downloads anything."""
    if os.environ.get('PRIVACY_SLATE_OCR', '1') == '0':
        return None
    try:
        import pytesseract  # noqa: F401
        import pypdfium2  # noqa: F401
    except ImportError:
        return None
    for path in (os.environ.get('TESSERACT_CMD'), shutil.which('tesseract'), WINDOWS_TESSERACT):
        if path and os.path.isfile(path):
            return path
    return None


def _ocr_score(data):
    """Quality of one OCR pass: confident words weigh by length; also the mean confidence."""
    confs = [float(c) for c, w in zip(data['conf'], data['text']) if str(w).strip() and float(c) >= 0]
    good = sum(len(str(w).strip()) for c, w in zip(data['conf'], data['text'])
               if float(c) >= 75 and sum(ch.isalnum() for ch in str(w)) >= 2
               and sum(ch.isalnum() for ch in str(w)) >= 0.7 * len(str(w).strip()))
    return good, (sum(confs) / len(confs) if confs else 0.0)


def _text_from(data):
    """Lines from image_to_data, in reading order, keeping block and line breaks."""
    lines, key, words = [], None, []
    for i, w in enumerate(data['text']):
        w = str(w).strip()
        k = (data['block_num'][i], data['par_num'][i], data['line_num'][i])
        if k != key:
            if words:
                lines.append((key, ' '.join(words)))
            key, words = k, []
        if w and float(data['conf'][i]) >= 0:
            words.append(w)
    if words:
        lines.append((key, ' '.join(words)))
    out, last_block = [], None
    for (block, _, _), line in lines:
        if last_block is not None and block != last_block:
            out.append('')
        out.append(line)
        last_block = block
    return '\n'.join(out)


def _deskew_angle(gray):
    """Small skew (up to 8 degrees) by the projection profile of a down-scaled, binarised page."""
    import numpy as np
    from PIL import Image
    small = gray.copy()
    small.thumbnail((900, 900))
    a = np.asarray(small, dtype=np.uint8)
    ink = Image.fromarray(((a < max(60, a.mean() - 40)) * 255).astype(np.uint8))
    best, angle = -1.0, 0.0
    for t in [x / 2 for x in range(-16, 17)]:
        rows = np.asarray(ink.rotate(t, expand=False, fillcolor=0), dtype=np.float32).sum(axis=1)
        score = float(np.var(np.diff(rows)))
        if score > best:
            best, angle = score, t
    return angle


def _ocr_page(image, languages):
    """Read one rendered page. Tries the four orientations, fixes a small skew, enlarges small print and
    keeps the pass with the most confident text. Returns (text, mean confidence)."""
    import pytesseract
    from PIL import ImageFilter, ImageOps
    from pytesseract import Output
    gray = ImageOps.autocontrast(image.convert('L'), cutoff=0)

    def run(img, psm):
        data = pytesseract.image_to_data(img, lang=languages, config=f'--psm {psm}', output_type=Output.DICT)
        return _ocr_score(data), data

    (score, conf), data = run(gray, 3)
    if score >= 120 and conf >= 75:
        return _text_from(data), conf  # clean scan: one pass is enough
    # orientation: quick passes on a smaller copy
    small = gray.copy()
    small.thumbnail((1600, 1600))
    rotation = max((0, 90, 180, 270), key=lambda r: run(small.rotate(r, expand=True), 6)[0][0])
    page = gray.rotate(rotation, expand=True, fillcolor=255) if rotation else gray
    skew = _deskew_angle(page)
    if abs(skew) >= 0.5:
        page = page.rotate(skew, expand=True, fillcolor=255, resample=3)
    best = ((score, conf), data)
    candidates = [page, page.resize((page.width * 2, page.height * 2), 1).filter(ImageFilter.UnsharpMask(2, 80, 2))]
    for img in candidates:
        for psm in (3, 6, 11):
            result = run(img, psm)
            if result[0][0] > best[0][0]:
                best = result
    (score, conf), data = best
    return _text_from(data), conf


def ocr_pdf(data, count):
    """Render each page in memory and read it with Tesseract (Vietnamese + English when installed)."""
    binary = tesseract()
    if binary is None or count > MAX_OCR_PAGES:
        raise ExtractionError('NO_TEXT_LAYER')
    import pypdfium2 as pdfium
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = binary
    try:
        installed = set(pytesseract.get_languages(config=''))
    except Exception:
        installed = set()
    languages = '+'.join(code for code in ('vie', 'eng') if code in installed) or 'eng'
    document = pdfium.PdfDocument(data)
    b, empty, weak, count = _Builder(), [], [], len(document)
    try:
        for i in range(count):
            image = document[i].render(scale=OCR_DPI / 72).to_pil()
            text, conf = _ocr_page(image, languages)
            if len(text.strip()) < 10:
                empty.append(i + 1)
            elif conf < 55:
                weak.append(i + 1)
            b.add(text, 'page', f'Trang {i + 1}')
    except ExtractionError:
        raise
    except Exception:
        raise ExtractionError('NO_TEXT_LAYER') from None
    finally:
        document.close()
    if not b.text().strip():
        raise ExtractionError('NO_TEXT_LAYER')
    warnings = ['OCR_USED'] + ([f'EMPTY_PAGES:{",".join(map(str, empty))}'] if empty else [])
    if weak:
        warnings.append(f'OCR_LOW_CONFIDENCE:{",".join(map(str, weak))}')
    if 'vie' not in installed:
        warnings.append('OCR_NO_VIETNAMESE')
    return b, count, warnings


def extract_pdf(data):
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(''):
            raise ExtractionError('PASSWORD_PROTECTED')
        pages = reader.pages
        if len(pages) > MAX_PAGES:
            raise ExtractionError('TOO_MANY_PAGES')
        b, empty = _Builder(), []
        for i, page in enumerate(pages, start=1):
            text = page.extract_text() or ''
            if len(text.strip()) < 10:
                empty.append(i)
            b.add(text, 'page', f'Trang {i}')
    except ExtractionError:
        raise
    except (PdfReadError, Exception):
        raise ExtractionError('CORRUPTED') from None
    if not b.text().strip() or len(empty) == len(pages):
        return ocr_pdf(data, len(pages))
    warnings = [f'EMPTY_PAGES:{",".join(map(str, empty))}'] if empty else []
    return b, len(pages), warnings


def extract(data: bytes) -> dict:
    if not data:
        raise ExtractionError('EMPTY_FILE')
    if len(data) > MAX_BYTES:
        raise ExtractionError('FILE_TOO_LARGE')
    kind = sniff(data)
    builder, pages, warnings = {'txt': extract_txt, 'docx': extract_docx, 'pdf': extract_pdf}[kind](data)
    text = builder.text()
    if not text.strip():
        raise ExtractionError('NO_TEXT_LAYER' if kind == 'pdf' else 'EMPTY_FILE')
    odd = sum(1 for c in text if c == '\ufffd' or unicodedata.category(c) in ('Co', 'Cn'))
    if odd / max(len(text), 1) > 0.02:
        warnings.append('GARBLED_TEXT')
    # PDFs whose font lacks precomposed Vietnamese glyphs extract "Nguy n ... ễ": marks come apart.
    tokens = text.split()
    detached = sum(1 for t in tokens if len(t) == 1 and t in DETACHED)
    if detached >= 3 and detached / max(len(tokens), 1) > 0.03:
        warnings.append('DIACRITICS_DETACHED')
    return {'kind': kind, 'text': text, 'characters': len(text), 'pages': pages,
            'segments': builder.segments, 'warnings': warnings}
