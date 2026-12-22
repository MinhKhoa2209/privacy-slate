"""Rules for Vietnamese personal data (v4). Numbers are only reported with evidence.

* PHONE: a valid Vietnamese mobile/landline prefix, or any 8-11 digit number after a phone cue.
* NATIONAL_ID, TAX_ID, PASSPORT, BANK_ACCOUNT: only after a field cue such as "CCCD:" or "STK".
  A 12-digit number on its own is never reported.
* PERSON: names after a field cue ("Họ tên:") or a common Vietnamese surname followed by
  capitalised syllables, unless the words before it show a street, school, place or company.
"""
import re
import unicodedata

from .entities import Candidate

UP = 'A-ZĐÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ'
LOW = 'a-zđàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ'
SYL = f'[{UP}][{LOW}]{{0,7}}'
NAME = f'{SYL}(?:[ \\t]+{SYL}){{1,4}}'
NAME_ANY = f'{SYL}(?:[ \\t]+{SYL}){{0,4}}'

SURNAMES = {
    'Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Huỳnh', 'Phan', 'Vũ', 'Võ', 'Đặng', 'Bùi', 'Đỗ', 'Hồ', 'Ngô', 'Dương',
    'Lý', 'Đào', 'Đoàn', 'Vương', 'Trịnh', 'Đinh', 'Lâm', 'Phùng', 'Mai', 'Tô', 'Trương', 'Hà', 'Thái', 'Cao', 'Lưu',
    'Tạ', 'Châu', 'Quách', 'Kiều', 'Tăng', 'Lương', 'Mạc', 'La', 'Thân', 'Triệu', 'Hứa', 'Diệp', 'Giang', 'Khúc',
    'Nghiêm', 'Tống', 'Lã', 'Lại', 'Lục', 'Ninh', 'Phí', 'Tôn', 'Ung', 'Vi', 'Âu', 'Doãn', 'Khổng', 'Chu', 'Từ',
    'Quan', 'Văn', 'Mẫn', 'Bạch', 'Đàm', 'Hàn', 'Hầu', 'Kha', 'Lỗ', 'Mạnh', 'Nông', 'Ông', 'Sầm', 'Thạch', 'Tiêu',
}
# Without diacritics only distinctive surnames, so English words are not taken for names.
FOLDED_SURNAMES = {'Ly', 'Nguyen', 'Tran', 'Pham', 'Hoang', 'Huynh', 'Phan', 'Dang', 'Bui', 'Dinh', 'Ngo', 'Duong', 'Trinh',
                   'Truong', 'Luong', 'Doan', 'Dao', 'Trieu', 'Quach', 'Phung', 'Vuong', 'Vo', 'Vu', 'Le', 'Ho', 'Do'}
SHORT_FOLDED = {'Le', 'Ho', 'Do', 'Vo', 'Vu', 'Ly'}  # need three syllables
MIDDLE = {'Van', 'Thi', 'Minh', 'Duc', 'Quang', 'Ngoc', 'Thanh', 'Huu', 'Hoang', 'Thu', 'Kim', 'Anh', 'Xuan', 'Hong',
          'Gia', 'Bao', 'Tuan', 'Quoc', 'Tien', 'Hai', 'Phuong', 'Thuy', 'Mai', 'Lan', 'Dinh', 'Cong', 'Tan', 'Nhu'}
# Words that turn a following name into a place, street, school, company or event.
NOT_A_PERSON_BEFORE = re.compile(
    r'(?<![\w])(?:đường|phố|ngõ|ngách|hẻm|kiệt|quận|q\.|phường|p\.|huyện|xã|thị\s+xã|thị\s+trấn|tỉnh|thành\s+phố|tp\.?|thôn|'
    r'làng|ấp|khu|khu\s+phố|tòa\s+nhà|chung\s+cư|cầu|chợ|bến|sông|núi|hồ|đảo|trường|thpt|thcs|th|đại\s+học|'
    r'học\s+viện|bệnh\s+viện|bv|công\s+ty|cty|tập\s+đoàn|ngân\s+hàng|nhà\s+thờ|chùa|đền|lăng|tượng|quảng\s+trường|'
    r'công\s+viên|sân|giải|cúp|giải\s+thưởng|tác\s+phẩm|phim|sách|bài|street|road|st\.|district|ward|city|school|university|'
    r'qua|ga|tại|ở)[\s.,:]*$|\b\d+[A-Za-z]?(?:/\d+)*\s+$', re.I)
PLACES = {'Hà Nội', 'Hà Giang', 'Hà Nam', 'Hà Tĩnh', 'Hà Đông', 'Cao Bằng', 'Lâm Đồng', 'Hồ Chí Minh', 'Thái Bình',
          'Thái Nguyên', 'Lai Châu', 'Hồ Gươm', 'Hồ Tây', 'Phan Thiết', 'Phan Rang', 'Lê Lợi', 'Trần Hưng Đạo',
          'Lý Thường Kiệt', 'Hai Bà Trưng', 'Nguyễn Huệ', 'Lê Duẩn', 'Nguyễn Trãi', 'Lê Lai', 'Quang Trung',
          'Phạm Văn Đồng', 'Võ Văn Kiệt', 'Mai Châu', 'Hà Tiên', 'Châu Đốc', 'Tây Ninh', 'Giang Nam'}
TITLE_BEFORE = re.compile(r'(?<![\w])(?:anh|chị|chi|ông|bà|em|cô|chú|bác|thầy|thay|bạn|cháu|cụ|dì|mợ|liên\s+hệ|gặp|nhờ|'
                          r'bs\.?|ths\.?|ts\.?)\s+$', re.I)
TITLE_WORDS = {'Anh', 'Chị', 'Ông', 'Bà', 'Em', 'Cô', 'Chú', 'Bác', 'Thầy', 'Bạn', 'Cháu', 'Cụ', 'Dì', 'Gửi', 'Mời', 'Cảm', 'Chúc'}
SELF_INTRO = re.compile(f'(?<![\\w])(?:tôi|toi|mình|minh|em|tớ|tui|anh|chị|chi)[ \\t]+(?:là|la|tên|ten|tên là|ten la)[ \\t]+(?-i:({SYL}(?:[ \\t]+{SYL}){{0,3}}))(?![{LOW}\\w])', re.I)
GREETING = re.compile(
    r'(?<![\w])(?:hi|hello|hey|dear|thanks|thank\s+you|cảm\s+ơn|cám\s+ơn|cam\s+on|gửi|gui|nhờ|nho|ask|ping|cc)[ \t]*,?[ \t]+'
    r"(?-i:([A-Z' + UP + r'][\w'\-]+(?:[ \t]+[A-Z' + UP + r'][\w'\-]+){0,2}))|(?<![\w@])@(?-i:([A-Z' + UP + r'][\w'\-]+))", re.I)
AND_NAME = re.compile(r"[ \t]+(?:và|va|and|&)[ \t]+(?-i:([A-Z' + UP + r'][\w'\-]+(?:[ \t]+[A-Z' + UP + r'][\w'\-]+){0,2}))", re.I)
NOT_NAMES = {'Team', 'All', 'Everyone', 'Anh', 'Chị', 'Em', 'Mr', 'Ms', 'Mrs', 'Dr', 'Sir', 'Madam', 'Customer', 'Quý', 'Bạn', 'Các',
             'Mọi', 'Ban', 'Phòng', 'Công', 'Thầy', 'Cô', 'Bác', 'Chú', 'Ông', 'Bà', 'Chú', 'Dì', 'Cháu', 'Con', 'Mẹ', 'Bố', 'Ba',
             'Team', 'Guys', 'Ms.', 'Mr.', 'Professor', 'Prof', 'Doctor', 'Quý', 'Khách', 'Nhóm', 'Lớp', 'Hội', 'Văn', 'Trung', 'Sở'}
CAPS_NAME = re.compile(f'(?<![\\w])([{UP}]{{1,7}}(?:[ \\t]+[{UP}]{{1,7}}){{1,4}})(?![\\w])')

FIELD_NAME = re.compile(
    r'(?im)(?:^|[\n|;])[ \t>*_-]*(?:\*\*)?(?:họ\s+(?:và\s+)?tên|tên\s+(?:khách\s+hàng|người\s+\w+|bệnh\s+nhân|'
    r'học\s+sinh|sinh\s+viên|nhân\s+viên|chủ\s+tài\s+khoản)|người\s+(?:liên\s+hệ|đại\s+diện|nhận|gửi|bảo\s+lãnh)|'
    r'chủ\s+tài\s+khoản|ho\s+(?:va\s+)?ten|nguoi\s+lien\s+he)(?:\*\*)?[ \t]*[:|][ \t]*(?:\*\*)?[ \t]*'
    r'(?:(?:ông|bà|anh|chị|ong|ba|chi)[ \t]+)?(?-i:(' + NAME_ANY + '))')

MOBILE = re.compile(r'^0(?:3[2-9]|5[25689]|7[06-9]|8[1-9]|9\d)\d{7}$')
LANDLINE = re.compile(r'^02\d{9}$')
VN_SYLLABLE = re.compile(r'^(?:ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdghklmnprstvx])?[aeiouy]{1,3}(?:ch|ng|nh|[cmnpt])?$')


def looks_foreign(value):
    """True when a capitalised name cannot be Vietnamese: no Vietnamese letters and a word that is no Vietnamese syllable."""
    words = [w for w in re.split(r"[\s'\-]+", value) if w]
    if any(c in 'ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ' for c in value.lower()):
        return False
    return any(not VN_SYLLABLE.match(_fold(w).lower()) for w in words)


PHONE_SHAPE = re.compile(r'(?<![\w+.])(?:\+84|\(\+84\)|84|0)(?:[ .\-]?\d){8,10}(?![\w])')
PHONE_CUE = re.compile(r'(?<![\w])(?:sđt|sdt|đt|dt|điện\s+thoại|dien\s+thoai|di\s+động|di\s+dong|hotline|zalo|liên\s+hệ|'
                       r'lien\s+he|gọi|goi|nhắn\s+tin|tel\.?|phone|mobile|fax)[^\d\n]{0,20}$', re.I)
NOT_PHONE_CUE = re.compile(r'(?<![\w])(?:mã|ma|số\s+đơn|đơn\s+hàng|hợp\s+đồng|hop\s+dong|hóa\s+đơn|hoa\s+don|vận\s+đơn|order|invoice|tracking|ref|'
                           r'stk|mst|cccd|cmnd|tài\s+khoản|tai\s+khoan|account|id)\b[^\d\n]{0,15}$', re.I)
ANY_NUMBER = re.compile(r'(?<![\w+])\+?\d(?:[ .\-]?\d){7,10}(?![\w])')

PROVINCES = {'001', '002', '004', '006', '008', '010', '011', '012', '014', '015', '017', '019', '020', '022', '024',
             '025', '026', '027', '030', '031', '033', '034', '035', '036', '037', '038', '040', '042', '044', '045',
             '046', '048', '049', '051', '052', '054', '056', '058', '060', '062', '064', '066', '067', '068', '070',
             '072', '074', '075', '077', '079', '080', '082', '083', '084', '086', '087', '089', '091', '092', '093',
             '094', '095', '096'}
GAP = r'[^\d\n]{0,25}?'
CUED = [
    ('NATIONAL_ID', re.compile(r'(?:cccd|cmnd|cmtnd|căn\s+cước(?:\s+công\s+dân)?|can\s+cuoc|chứng\s+minh\s+(?:nhân\s+dân|thư)|'
                               r'số\s+định\s+danh(?:\s+cá\s+nhân)?|national\s+id(?:\s+(?:no\.?|number))?|id\s+card(?:\s+no\.?)?)'
                               + GAP + r'(?<!\d)(\d{3}[ .]?\d{3}[ .]?\d{3}(?:[ .]?\d{3})?)(?![\d\w])', re.I), 'rule:national-id-cue'),
    ('TAX_ID', re.compile(r'(?:mst|mã\s+số\s+thuế|ma\s+so\s+thue|tax\s+(?:id|code|number))' + GAP +
                          r'(?<!\d)(\d{10}(?:-\d{3})?)(?![\d\w])', re.I), 'rule:tax-id-cue'),
    ('PASSPORT', re.compile(r'(?:hộ\s+chiếu|ho\s+chieu|passport(?:\s+(?:no\.?|number))?)' + GAP +
                            r'(?<![\w])([A-Z]{1,2}\d{6,8})(?![\w])', re.I), 'rule:passport-cue'),
    ('BANK_ACCOUNT', re.compile(r'(?:stk|số\s+tài\s+khoản|so\s+tai\s+khoan|tài\s+khoản\s+(?:ngân\s+hàng|số)|'
                                r'account\s+(?:no\.?|number)|bank\s+account)' + GAP +
                                r'(?<![\w])(\d(?:[ .\-]?\d){5,18})(?![\d\w])', re.I), 'rule:bank-account-cue'),
]


def _digits(value):
    return ''.join(c for c in value if c.isdigit())


def vn_phone_valid(value):
    d = _digits(value)
    if value.lstrip('(').startswith(('+84', '84')) and d.startswith('84'):
        d = '0' + d[2:]
    return bool(MOBILE.match(d) or LANDLINE.match(d))


def phones(text, prefix_rule=True):
    """prefix_rule=False (English paragraphs): only numbers after a phone cue."""
    found = []
    for m in PHONE_SHAPE.finditer(text if prefix_rule else ''):
        if vn_phone_valid(m.group()) and not NOT_PHONE_CUE.search(text[max(0, m.start() - 30):m.start()]):
            found.append(Candidate(m.start(), m.end(), 'PHONE', ('rule:phone-vn',)))
    taken = [(c.start, c.end) for c in found]
    for m in ANY_NUMBER.finditer(text):
        if any(a < m.end() and m.start() < b for a, b in taken):
            continue
        if 8 <= len(_digits(m.group())) <= 11 and PHONE_CUE.search(text[max(0, m.start() - 40):m.start()]):
            found.append(Candidate(m.start(), m.end(), 'PHONE', ('rule:phone-vn-cue',)))
    return found


def identifiers(text):
    found = []
    for label, pattern, detector in CUED:
        for m in pattern.finditer(text):
            value = m.group(1)
            if label == 'NATIONAL_ID':
                d = _digits(value)
                if len(d) not in (9, 12) or (len(d) == 12 and d[:3] not in PROVINCES):
                    continue
            if label == 'BANK_ACCOUNT' and not 6 <= len(_digits(value)) <= 19:
                continue
            found.append(Candidate(m.start(1), m.end(1), label, (detector,)))
    return found


def _fold(word):
    return ''.join(c for c in unicodedata.normalize('NFD', word) if not unicodedata.combining(c)).replace('đ', 'd').replace('Đ', 'D')


def _is_name(words):
    first = words[0]
    if first in SURNAMES and not ' '.join(words).isascii():
        return len(words) >= 2
    folded = [_fold(w) for w in words]
    if folded != words:  # has diacritics but no known surname
        return False
    if first in FOLDED_SURNAMES:
        if first in SHORT_FOLDED:
            return len(words) >= 3 and words[1] in MIDDLE
        return len(words) >= 2
    return False


def _blocked(text, start, value):
    if value in PLACES or any(value.startswith(p + ' ') for p in PLACES):
        return True
    return bool(NOT_A_PERSON_BEFORE.search(text[max(0, start - 24):start]))


def greeting_names(text):
    """Given names after a greeting or thanks ("Hi Rachel", "Cảm ơn Sophie", "@Long"), plus "X và Y"."""
    found = []
    for m in GREETING.finditer(text):
        g = 1 if m.group(1) else 2
        words = m.group(g).split()
        while words and words[-1] in NOT_NAMES:
            words.pop()
        if not words or words[0] in NOT_NAMES or words[0].rstrip('.') in NOT_NAMES:
            continue
        a = m.start(g)
        b = a + len(' '.join(words)) if text[a:a + len(' '.join(words))] == ' '.join(words) else m.end(g)
        found.append(Candidate(a, b, 'PERSON', ('rule:name-greeting',)))
        nxt = AND_NAME.match(text, b)
        if nxt and nxt.group(1).split()[0] not in NOT_NAMES:
            found.append(Candidate(nxt.start(1), nxt.end(1), 'PERSON', ('rule:name-greeting',)))
    return found


def names(text, recall=False, strict=False):
    """strict (English paragraphs): only field labels, surname-led full names and names in capitals."""
    found = []
    for m in FIELD_NAME.finditer(text):
        found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-field-vi',)))
    pattern = re.compile(f'(?<![{UP}{LOW}\\w])({NAME})(?![{LOW}\\w])')
    for m in pattern.finditer(text):
        words = m.group(1).split()
        # trim trailing capitalised words that start a new sentence part (e.g. "Nguyễn Văn An Hôm")
        start = m.start(1)
        while len(words) > 1 and words[0] in TITLE_WORDS:
            start += len(words[0]) + len(text[start + len(words[0]):]) - len(text[start + len(words[0]):].lstrip(' \t'))
            words.pop(0)
        while len(words) > 2 and words[-1] in {'Hôm', 'Ngày', 'Tháng', 'Năm', 'Chị', 'Xin', 'Cảm', 'Trân'}:
            words.pop()
        value = ' '.join(words)
        if len(words) == 1:  # "Anh Thịnh": a title then a given name
            if not strict and TITLE_BEFORE.search(text[max(0, start - 8):start]) and not _blocked(text, start, value):
                found.append(Candidate(start, start + len(value), 'PERSON', ('rule:name-title-vi',)))
            continue
        if not _is_name(words) or _blocked(text, start, value):
            continue
        end = start + len(value) if text[start:start + len(value)] == value else m.end(1)
        found.append(Candidate(start, end, 'PERSON', ('rule:name-vi',)))
    if strict:
        for m in CAPS_NAME.finditer(text):
            if _is_name([w.capitalize() for w in m.group(1).split()]):
                found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-caps-vi',)))
        return _dedupe(found)
    found += greeting_names(text)
    # given name after a title: "anh Nam", "chị Ngọc Anh", "chi Mai"
    for m in re.finditer(f'(?<![\\w])({SYL}(?:[ \\t]+{SYL})?)(?![{LOW}\\w])', text):
        if TITLE_BEFORE.search(text[max(0, m.start() - 8):m.start()]) and not _blocked(text, m.start(), m.group(1)):
            found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-title-vi',)))
    # self-introduction: "mình là Hưng", "em la Hoa", "tôi tên Lan"
    for m in SELF_INTRO.finditer(text):
        if not _blocked(text, m.start(1), m.group(1)):
            found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-intro-vi',)))
    # names in capitals on forms: "NGUYỄN THỊ THU TRANG", "PHAM THI NGOC ANH"
    for m in CAPS_NAME.finditer(text):
        words = [w.capitalize() for w in m.group(1).split()]
        if _is_name(words):
            found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-caps-vi',)))
    if recall:  # repeat given names already found elsewhere in the text
        given = {text[c.start:c.end].split()[-1] for c in found if c.label == 'PERSON'}
        for g in given:
            for m in re.finditer(f'(?<![{UP}{LOW}\\w]){re.escape(g)}(?![{LOW}\\w])', text):
                found.append(Candidate(m.start(), m.end(), 'PERSON', ('rule:name-propagation-vi',)))
    return _dedupe(found)


def _dedupe(spans):
    kept = []
    for s in sorted(spans, key=lambda c: (-(c.end - c.start), c.start)):
        if not any(s.start < k.end and k.start < s.end for k in kept):
            kept.append(s)
    return sorted(kept, key=lambda c: c.start)


def detect(text, sensitivity='balanced'):
    """All Vietnamese-rule candidates. Overlaps with model spans are resolved later."""
    return phones(text) + identifiers(text) + names(text, recall=sensitivity == 'recall')
