"""Masked copies of the original file: DOCX with text replaced in place, PDF rasterised with black boxes.

Both run in memory. DOCX keeps layout and formatting; every occurrence of a selected value is
replaced run by run, including headers, footers, foot/endnotes and text boxes. Files with tracked
changes or comments are refused, because the hidden revision text would survive. Document
properties (author, company, title...) are cleared.

PDF export does not edit the PDF: each page is rendered to an image, the boxes of the selected
values (found through the PDF text layer) are painted black, and a new image-only PDF is written.
Nothing of the original text layer, metadata, links or attachments is carried over. The cost is
that the result is no longer searchable and is larger than the original.
"""
import io
import re
import unicodedata
import zipfile
from lxml import etree
from .documents import MAX_UNZIPPED, ExtractionError

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
TEXT_PARTS = re.compile(r'^word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$')
PDF_DPI = 150
PAD = 1.5  # points around each painted box


def _pieces(value):
    """Search forms of a value: the whole value, else the lines or table cells it spans."""
    pieces = [p.strip() for p in re.split(r'\n+|\s\|\s', value) if p.strip()]
    forms = []
    for piece in pieces:
        for form in (piece, unicodedata.normalize('NFD', piece)):
            if form not in forms:
                forms.append(form)
    return forms


def _replace_in_paragraph(texts, targets):
    """Replace every occurrence of each target inside one paragraph's w:t nodes. Returns hits."""
    joined = ''.join(t.text or '' for t in texts)
    if not joined:
        return 0
    found = []
    taken = [False] * len(joined)
    for value, replacement in targets:  # longest first: a long value wins over its substrings
        start = joined.find(value)
        while start >= 0:
            end = start + len(value)
            if not any(taken[start:end]):
                found.append((start, end, replacement))
                for i in range(start, end):
                    taken[i] = True
            start = joined.find(value, start + 1)
    if not found:
        return 0
    bounds, position = [], 0
    for node in texts:
        length = len(node.text or '')
        bounds.append((position, position + length))
        position += length
    for start, end, replacement in sorted(found, reverse=True):
        first = True
        for node, (a, b) in zip(texts, bounds):
            if b <= start or a >= end:
                continue
            text = node.text or ''
            local_start, local_end = max(start, a) - a, min(end, b) - a
            node.text = text[:local_start] + (replacement if first else '') + text[local_end:]
            node.set(XML_SPACE, 'preserve')
            first = False
    return len(found)


def _paragraph_texts(root):
    for paragraph in root.iter(f'{{{W}}}p'):
        texts = [t for t in paragraph.iter(f'{{{W}}}t')]
        if texts:
            yield texts


def _clear_properties(name, data):
    root = etree.fromstring(data)
    if name == 'docProps/core.xml':
        for child in list(root):
            root.remove(child)
    elif name == 'docProps/custom.xml':
        for child in list(root):
            root.remove(child)
    elif name == 'docProps/app.xml':
        for child in root:
            if etree.QName(child).localname in ('Company', 'Manager', 'HyperlinkBase'):
                child.text = ''
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def mask_docx(data: bytes, chosen: list[dict]) -> tuple[bytes, dict]:
    targets = []
    for entity in chosen:
        for form in _pieces(entity['value']):
            targets.append((form, entity['replacement']))
    targets.sort(key=lambda item: -len(item[0]))
    try:
        source = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ExtractionError('CORRUPTED') from None
    if sum(i.file_size for i in source.infolist()) > MAX_UNZIPPED:
        raise ExtractionError('FILE_TOO_LARGE')
    names = source.namelist()
    if 'word/comments.xml' in names and b'<w:comment ' in source.read('word/comments.xml'):
        raise ExtractionError('HAS_COMMENTS')
    hits, remaining_text = 0, []
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as target:
        for info in source.infolist():
            content = source.read(info.filename)
            if TEXT_PARTS.match(info.filename):
                root = etree.fromstring(content)
                if root.find(f'.//{{{W}}}ins') is not None or root.find(f'.//{{{W}}}del') is not None:
                    raise ExtractionError('TRACKED_CHANGES')
                for texts in _paragraph_texts(root):
                    hits += _replace_in_paragraph(texts, targets)
                    remaining_text.append(''.join(t.text or '' for t in texts))
                content = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
            elif info.filename in ('docProps/core.xml', 'docProps/custom.xml', 'docProps/app.xml'):
                content = _clear_properties(info.filename, content)
            target.writestr(info, content)
    joined = unicodedata.normalize('NFC', '\n'.join(remaining_text))
    left = sum(1 for e in chosen if e['value'] in joined and e['value'] not in e['replacement'])
    if left:
        raise ExtractionError('EXPORT_INCOMPLETE')
    return output.getvalue(), {'replaced': hits, 'not_found': 0}


def _boxes(textpage, value):
    """PDF-space rectangles of every occurrence of a value (whole value first, then its lines)."""
    rects = []
    for form in [value, ' '.join(value.split())] + _pieces(value):
        searcher = textpage.search(form, match_case=True, match_whole_word=False)
        try:
            while True:
                hit = searcher.get_next()
                if not hit:
                    break
                index, count = hit
                for i in range(textpage.count_rects(index, count)):
                    rects.append(textpage.get_rect(i))
        finally:
            searcher.close()
        if rects:
            break
    return rects


def redact_pdf(data: bytes, chosen: list[dict]) -> tuple[bytes, dict]:
    import pypdfium2 as pdfium
    from PIL import ImageDraw
    try:
        document = pdfium.PdfDocument(data)
    except Exception:
        raise ExtractionError('CORRUPTED') from None
    values = list(dict.fromkeys(e['value'] for e in chosen))
    found, images, boxes_total = set(), [], 0
    scale = PDF_DPI / 72
    try:
        for page in document:
            rotation = page.get_rotation()
            if rotation:
                page.set_rotation(0)
            width, height = page.get_size()
            textpage = page.get_textpage()
            boxes = []
            for value in values:
                rects = _boxes(textpage, value)
                if rects:
                    found.add(value)
                    boxes.extend(rects)
            textpage.close()
            image = page.render(scale=scale).to_pil().convert('RGB')
            draw = ImageDraw.Draw(image)
            for left, bottom, right, top in boxes:
                draw.rectangle([(left - PAD) * scale, (height - top - PAD) * scale,
                                (right + PAD) * scale, (height - bottom + PAD) * scale], fill='black')
            boxes_total += len(boxes)
            if rotation:
                image = image.rotate(-rotation, expand=True)
            images.append(image)
            page.close()
    finally:
        document.close()
    missing = len(values) - len(found)
    if missing:
        raise ExtractionError('EXPORT_INCOMPLETE')
    output = io.BytesIO()
    images[0].save(output, 'PDF', save_all=True, append_images=images[1:], resolution=PDF_DPI)
    return output.getvalue(), {'replaced': boxes_total, 'not_found': 0}
