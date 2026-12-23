"""Rules for postal addresses (Vietnamese and English-style Vietnamese addresses), v4.2.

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
    r'chung\s+cư|khu\s+tập\s+thể|floor|room|lot|apartment|unit|gate|tower|block|quốc\s+lộ|tỉnh\s+lộ|ql|tl)\s+(?=(?-i:[\d' + UP + r']))'
    r'|\d{1,3}(?:st|nd|rd|th)\s+floor)', re.I)
CUE = re.compile(
    r'(?<![\w])(?:địa\s+chỉ(?:\s+(?:liên\s+hệ|nhận(?:\s+thư)?|giao\s+hàng|công\s+ty|kinh\s+doanh|cũ|mới))?|đ/c|đc|dia\s+chi|'
    r'quê\s+quán|nguyên\s+quán|nơi\s+sinh|place\s+of\s+(?:origin|residence|birth)|'
    r'nơi\s+ở(?:\s+hiện\s+tại)?|(?:nơi\s+)?thường\s+trú|tạm\s+trú(?:\s+tại)?|trụ\s+sở(?:\s+chính)?|giao(?:\s+hàng)?\s+(?:tới|đến|den|toi|về)|'
    r'gửi(?:\s+hàng)?\s+(?:tới|về|đến)|chuyển(?:\s+nhà)?\s+về|chuyển\s+phát\s+nhanh\s+tới|'
    r'(?:delivery|shipping|office|new|our\s+\w+\s+office)?\s*address|venue|location|pickup\s+point)'
    r'(?:[ \t]*/[ \t]*[A-Za-z][A-Za-z ]{2,30})?\s*(?:is|:|-|–|tại|at)?\s*:?\s*',
    re.I)
STOP = re.compile(r'\n|;|\s[–—|]\s|\s\(|\.\s+(?=[' + UP + r'])(?<!TP\.\s)(?<!Tp\.\s)(?<!Q\.\s)(?<!P\.\s)|[.!?](?=\s*$)')
TAIL = re.compile(r'(?:,\s*)?(?<![\w])(?:người\s+nhận|receiver|recipient|sđt|điện\s+thoại|phone|tel|người\s+liên\s+hệ|anh|chị|em|'
                  r'mở\s+cửa|trước|truoc|từ\s+tháng|để|nhờ|là|rồi|(?-i:nhé|nha|nhe)|lúc|luc|vào|khai\s+giảng|dress\s+code|'
                  r'bring|đặt|còn|tạm|parking|gửi\s+xe|driver|văn\s+phòng\s+hcm|move-in|please|pls|ai|mọi\s+người)\b.*$',
                  re.I | re.S)
ADMIN_WORDS = re.compile(r'^(?:phường|p\.|xã|thị\s+trấn|thị\s+xã|quận|q\.|huyện|tỉnh|tp\.?|thành\s+phố|ấp|thôn|xóm|tổ|ward|'
                         r'district|city|province|phuong|quan|huyen|tinh)$', re.I)


def _parts(value):
    return [p.strip() for p in value.split(',') if p.strip()]


STREET = re.compile(r'(?<![\w])(?:đường|phố|ngõ|ngách|hẻm|kiệt|quốc\s+lộ|tỉnh\s+lộ|street|st\.|road|rd\.|avenue|ave\.|lane|highway|'
                    r'boulevard|duong|pho|ngo|hem)(?![\w])', re.I)
MONTHS = re.compile(r'^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|tháng|thang)', re.I)


UNIT = re.compile(r'(?:số|so|tầng|lầu|phòng|block|tòa(?:\s+nhà)?|nhà|lô|kho|ki-ốt|kiốt|hẻm|ngõ|ngách|kiệt|ấp|thôn|xóm|chung\s+cư|'
                  r'khu|floor|room|lot|apartment|unit|gate|tower|chợ|bệnh\s+viện|trường|ga|sân\s+bay|cảng|bến|bản|'
                  r'level|suite|villa|warehouse|ktx|kí\s+túc\s+xá|hộp\s+thư|căn(?:\s+hộ)?|\d+(?:st|nd|rd|th))(?![\w])', re.I)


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


def _trim_last(value):
    """The last part ends at its first lower-case word ("Ha Noi truoc 18h"); a lone given name there is dropped."""
    parts = value.split(',')
    if len(parts) < 2:
        return value
    last = parts[-1]
    words = last.split()
    if not words or ADMIN.match(last.strip()) or STREET.match(last.strip()) or UNIT.match(last.strip()):
        return value
    keep = []
    for w in words:
        if w[:1].islower() and not w[:1].isdigit():
            break
        keep.append(w)
    if not keep:
        return ','.join(parts[:-1])
    if len(keep) == 1 and not keep[0].isupper() and len(keep) < len(words) and keep[0] not in ('Hanoi', 'Saigon', 'HCMC', 'Huế'):
        return ','.join(parts[:-1])  # "District 1, Bảo qua nhé": a name, not a place
    return ','.join(parts[:-1]) + ',' + last[:last.index(keep[-1]) + len(keep[-1])]


def _extent(text, start, limit=160):
    """End of an address that begins at `start`: stop at a line break, a dash, a bracket or a sentence end."""
    window = text[start:start + limit]
    m = STOP.search(window)
    value = window[:m.start()] if m else window
    value = _trim_last(TAIL.sub('', value).rstrip(' ,.')).rstrip(' ,.')
    return start + len(value)


PLACE_NAME_BEFORE = re.compile(r'(?:(?<![\w])(?i:at|tại|ở|venue|location|address|office|địa\s+chỉ|địa\s+điểm|to)\s*:?\s*)'
                               r'((?:[A-Z' + UP + r'][\w\-&\']*|[a-zà-ỹđ]+)(?:\s+(?:[A-Z' + UP + r'][\w\-&\']*|[a-zà-ỹđ]+)){0,5}),\s*$')


def detect(text):
    found = []
    for m in CUE.finditer(text):
        a = m.end()
        b = _extent(text, a)
        value = text[a:b]
        parts = _parts(value)
        numbered = any(any(ch.isdigit() for ch in p) and not ADMIN.match(p) for p in parts)
        admin_parts = sum(1 for p in parts if ADMIN.match(p))
        if not parts or ADMIN_WORDS.match(parts[-1].split()[-1]):
            continue  # "Công an phường": an admin word with no name after it
        if b > a and _accept(value) and (numbered or admin_parts >= 2 or len(parts) >= 3):
            found.append(Candidate(a, b, 'ADDRESS', ('rule:address-cue',)))
    for m in START.finditer(text):
        a = m.start()
        if any(c.start <= a < c.end for c in found):
            continue
        b = _extent(text, a)
        value = text[a:b]
        if b <= a or len(_parts(value)) < 2:
            continue
        # a building or venue name before the number: "at Dreamplex, 21 Nguyen Trung Ngan, District 1"
        head = PLACE_NAME_BEFORE.search(text[max(0, a - 60):a])
        if head and head.group(1)[:1].isupper() and len(head.group(1)) <= 45:
            a2 = a - len(text[max(0, a - 60):a]) + head.start(1)
            if _accept(text[a2:b]) and (_accept(value) or len(_parts(text[a2:b])) >= 3):
                found.append(Candidate(a2, b, 'ADDRESS', ('rule:address',)))
                continue
        if _accept(value):
            found.append(Candidate(a, b, 'ADDRESS', ('rule:address',)))
    kept = []
    for c in sorted(found, key=lambda c: (-(c.end - c.start), c.start)):
        if not any(c.start < k.end and k.start < c.end for k in kept):
            kept.append(c)
    return sorted(kept, key=lambda c: c.start)
