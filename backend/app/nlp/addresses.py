"""Rules for postal addresses (Vietnamese and English-style Vietnamese addresses), v4.1.

An address is a run of comma-separated parts that starts with a house number, a building/lot/floor,
or a field label ("Địa chỉ:", "Address:"), and is accepted only with evidence: an administrative
unit word (phường, quận, ward, district…) or at least three parts. A street name alone ("45 Lý Tự
Trọng") or a city alone ("ở Hà Nội") is not reported.
"""
import re

from .entities import Candidate

UP = 'A-ZĐÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ'
ADMIN = re.compile(
    r'(?<![\w])(?:phường|p\.|xã|thị\s+trấn|thị\s+xã|quận|q\.|huyện|tỉnh|tp\.?|thành\s+phố|ấp|thôn|xóm|khu\s+phố|tổ|'
    r'kcn|khu\s+công\s+nghiệp|khu\s+công\s+nghệ|phuong|quan|huyen|tinh|thanh\s+pho|'
    r'ward|district|city|province|industrial\s+park|commune)(?![\w])', re.I)
START = re.compile(
    r'(?<![\w/])(?:(?:số\s+)?\d{1,5}[A-Za-z]?(?:/\d{1,4}[A-Za-z]?)*\s+(?=[' + UP + r'a-zđ])'
    r'|(?:số|so)\s+\d'
    r'|(?:tầng|lầu|phòng|p\.|block|tòa(?:\s+nhà)?|nhà|lô|kho|ki-ốt|kiốt|hẻm|hem|ngõ|ngo|ngách|kiệt|ấp|thôn|xóm|'
    r'chung\s+cư|khu\s+tập\s+thể|floor|room|lot|apartment|unit|gate|tower|block)\s+(?=(?-i:[\d' + UP + r'])))', re.I)
CUE = re.compile(
    r'(?<![\w])(?:địa\s+chỉ(?:\s+(?:liên\s+hệ|nhận(?:\s+thư)?|giao\s+hàng|công\s+ty|kinh\s+doanh|cũ|mới))?|đ/c|đc|dia\s+chi|'
    r'nơi\s+ở(?:\s+hiện\s+tại)?|thường\s+trú|tạm\s+trú(?:\s+tại)?|trụ\s+sở(?:\s+chính)?|giao(?:\s+hàng)?\s+(?:tới|đến|den|toi|về)|'
    r'gửi(?:\s+hàng)?\s+(?:tới|về|đến)|chuyển(?:\s+nhà)?\s+về|chuyển\s+phát\s+nhanh\s+tới|'
    r'(?:delivery|shipping|office|new|our\s+\w+\s+office)?\s*address|venue|location|pickup\s+point)\s*(?:is|:|-|–|tại|at)?\s*:?\s*',
    re.I)
STOP = re.compile(r'\n|;|\s[–—|]\s|\s\(|\.\s+(?=[' + UP + r'])(?<!TP\.\s)(?<!Tp\.\s)(?<!Q\.\s)(?<!P\.\s)|[.!?](?=\s*$)')
TAIL = re.compile(r'(?:,\s*)?(?:người\s+nhận|receiver|recipient|sđt|điện\s+thoại|phone|tel|người\s+liên\s+hệ|anh|chị|em|'
                  r'mở\s+cửa|trước|từ\s+tháng|để|nhờ|là|rồi|nhé|nha|lúc|vào|khai\s+giảng|dress\s+code|bring|'
                  r'đặt|còn|tạm|parking|gửi\s+xe|driver|văn\s+phòng\s+hcm)\b.*$', re.I | re.S)


def _parts(value):
    return [p.strip() for p in value.split(',') if p.strip()]


STREET = re.compile(r'(?<![\w])(?:đường|phố|ngõ|ngách|hẻm|kiệt|quốc\s+lộ|tỉnh\s+lộ|street|st\.|road|rd\.|avenue|ave\.|lane|highway|'
                    r'boulevard|duong|pho|ngo|hem)(?![\w])', re.I)
MONTHS = re.compile(r'^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|tháng|thang)', re.I)


UNIT = re.compile(r'(?:số|so|tầng|lầu|phòng|block|tòa(?:\s+nhà)?|nhà|lô|kho|ki-ốt|kiốt|hẻm|ngõ|ngách|kiệt|ấp|thôn|xóm|chung\s+cư|'
                  r'khu|floor|room|lot|apartment|unit|gate|tower)(?![\w])', re.I)


def _shaped(part):
    """A part of an address is short and starts with a digit or a capital letter (or an admin word)."""
    words = part.split()
    return 0 < len(words) <= 7 and (part[0].isdigit() or part[0].isupper() or bool(ADMIN.match(part)) or bool(STREET.match(part))
                                     or bool(UNIT.match(part)))


def _accept(value):
    parts = _parts(value)
    if not parts or len(value) > 160 or re.match(r'^\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}', value):
        return False
    first = parts[0].split()
    if len(first) > 1 and first[0][0].isdigit() and MONTHS.match(first[1]):
        return False  # "15 Oct 2024", "12 tháng 3"
    if not all(_shaped(p) for p in parts):
        return False
    return bool(ADMIN.search(value)) or bool(STREET.search(value)) or len(parts) >= 3


def _extent(text, start, limit=160):
    """End of an address that begins at `start`: stop at a line break, a dash, a bracket or a sentence end."""
    window = text[start:start + limit]
    m = STOP.search(window)
    value = window[:m.start()] if m else window
    value = TAIL.sub('', value).rstrip(' ,.')
    return start + len(value)


def detect(text):
    found = []
    for m in CUE.finditer(text):
        a = m.end()
        b = _extent(text, a)
        value = text[a:b]
        if b > a and _accept(value) and (any(c.isdigit() for c in value) or ADMIN.search(value)):
            found.append(Candidate(a, b, 'ADDRESS', ('rule:address-cue',)))
    for m in START.finditer(text):
        a = m.start()
        if any(c.start <= a < c.end for c in found):
            continue
        b = _extent(text, a)
        value = text[a:b]
        if b > a and len(_parts(value)) >= 2 and _accept(value):
            found.append(Candidate(a, b, 'ADDRESS', ('rule:address',)))
    kept = []
    for c in sorted(found, key=lambda c: (-(c.end - c.start), c.start)):
        if not any(c.start < k.end and k.start < c.end for k in kept):
            kept.append(c)
    return sorted(kept, key=lambda c: c.start)
