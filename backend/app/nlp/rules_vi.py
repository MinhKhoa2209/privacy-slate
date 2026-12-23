"""Rules for Vietnamese personal data (v4.2). Numbers are only reported with evidence.

* PHONE: a valid Vietnamese mobile/landline prefix, or any 8-11 digit number after a phone cue.
* NATIONAL_ID, TAX_ID, PASSPORT, BANK_ACCOUNT: only after a field cue such as "CCCD:" or "STK".
  A 12-digit number on its own is never reported.
* PERSON: names after a field cue ("Họ tên:") or a common Vietnamese surname followed by
  capitalised syllables, unless the words before it show a street, school, place or company.
  v4.2 adds: names after a title or a role noun ("Chị Hải Yến", "shipper Hà Văn Tiến", "Driver Sang"),
  two- or three-syllable given names ("Bảo Long", "Ngoc Bich") when every syllable is a common given
  name and the words are no known place, names in a list next to a known name ("Phuong, Alex, Tùng
  và Hannah"), repeats of a name found elsewhere in the text, and vocatives in lower case ("bạn hoàng ơi").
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
    # less common and ethnic-minority surnames (v4.2)
    'Bế', 'Cầm', 'Lò', 'Lường', 'Sùng', 'Giàng', 'Vàng', 'Thào', 'Mã', 'Phó', 'Kim', 'Ma', 'Đồng', 'Giáp', 'Khương',
    'Viên', 'Lạc', 'Cù', 'Đới', 'Lam', 'Nghiêm', 'Quang', 'Thiều', 'Tào', 'Văng', 'Vy', 'Yên', 'An', 'Hoàng Phủ',
}
# Second words that make "Phó Giám đốc", "Kim Chi" (food) and similar phrases no names.
NOT_SECOND = {'Giám', 'Chủ', 'Hiệu', 'Trưởng', 'Thủ', 'Tổng', 'Bí', 'Chánh', 'Viện', 'Giáo'}
RARE_NOT_SECOND = {'Chi', 'Toàn', 'Ninh', 'Phú', 'Nhơn', 'Khê', 'Lão', 'Châu', 'Ngân', 'Loại', 'Bảo', 'Giang', 'Cương'}
RARE_SURNAMES = {'Phó', 'Kim', 'Ma', 'Đồng', 'An', 'Quang', 'Yên', 'Lam', 'Vy', 'Văng', 'Mã', 'Lạc', 'Viên'}
# Without diacritics only distinctive surnames, so English words are not taken for names.
FOLDED_SURNAMES = {'Ly', 'Nguyen', 'Tran', 'Pham', 'Hoang', 'Huynh', 'Phan', 'Dang', 'Bui', 'Dinh', 'Ngo', 'Duong', 'Trinh',
                   'Truong', 'Luong', 'Doan', 'Dao', 'Trieu', 'Quach', 'Phung', 'Vuong', 'Vo', 'Vu', 'Le', 'Ho', 'Do',
                   'Ha', 'Lam', 'Mai', 'Cao', 'Ta', 'To', 'Chau', 'Kieu', 'Luu', 'Thai', 'Tang', 'Khuc', 'Nghiem', 'Lai', 'Giang'}
SHORT_FOLDED = {'Le', 'Ho', 'Do', 'Vo', 'Vu', 'Ly', 'Ha', 'Lam', 'Mai', 'Cao', 'Ta', 'To', 'Chau', 'Thai', 'Tang', 'Lai',
                'Giang'}  # need three syllables
MIDDLE = {'Van', 'Thi', 'Minh', 'Duc', 'Quang', 'Ngoc', 'Thanh', 'Huu', 'Hoang', 'Thu', 'Kim', 'Anh', 'Xuan', 'Hong',
          'Gia', 'Bao', 'Tuan', 'Quoc', 'Tien', 'Hai', 'Phuong', 'Thuy', 'Mai', 'Lan', 'Dinh', 'Cong', 'Tan', 'Nhu',
          'Khanh', 'Thien', 'Trung', 'Viet', 'Hoai', 'Bich', 'My', 'Diem', 'Cam', 'Truc', 'Phuc', 'Hieu', 'Tri', 'Dang'}
# Common Vietnamese given and middle names (with diacritics). Two or three of them in a row, capitalised,
# are read as a given name ("Bảo Long", "Ngọc Hân") unless they are a known place.
GIVEN = set('''
An Anh Ánh Ân Bảo Bích Bình Cát Cẩm Châu Chi Chinh Công Cúc Cường Diễm Diệp Diệu Dung Duy Duyên Dũng Dương Đan Đạt Đăng Điệp
Định Đông Đức Gấm Giang Hà Hải Hạnh Hằng Hân Hậu Hiền Hiển Hiếu Hiệp Hoa Hòa Hoài Hoàn Hoàng Học Hồng Huân Huệ Hùng Hưng Hương
Hường Huy Huyền Huỳnh Kha Khang Khanh Khánh Khải Khang Khoa Khôi Khuê Kiên Kiệt Kim Kha Lam Lan Lâm Lệ Liên Liễu Linh Loan Lộc
Long Luân Lực Lương Ly Lý Mai Mạnh Minh My Mỹ Na Nam Nga Ngân Nghĩa Ngọc Nguyên Nguyệt Nhã Nhàn Nhân Nhật Nhi Nhiên Nhung Như
Oanh Phát Phi Phong Phú Phúc Phụng Phương Phượng Quân Quang Quế Quốc Quý Quyên Quyết Quỳnh Sang Sơn Sương Tài Tâm Tân Thái
Thanh Thành Thảo Thắm Thắng Thịnh Thơ Thu Thuận Thủy Thùy Thúy Thư Thương Thy Tiên Tiến Toàn Trang Trâm Trân Tri Trí Triết
Trinh Trọng Trung Trúc Tú Tuấn Tùng Tuyết Tường Uyên Vân Văn Vi Việt Vinh Vĩnh Võ Vũ Vy Xuân Yến Ý Bằng Cương Đào Hạ Kỳ Lợi
Nhu Tuệ Thiện Thiên Thục Thoa Trà Vương Hữu Gia Kiều Phước Thư Đình Hạnh Tường Hồ Khiêm Nhạn Diệu Mẫn Huyên Hiên Hậu Tín
'''.split())
GIVEN_FOLDED = {_w for _w in (''.join(c for c in unicodedata.normalize('NFD', g) if not unicodedata.combining(c))
                               .replace('đ', 'd').replace('Đ', 'D') for g in GIVEN)}
# Folded given names that are also everyday English words: never enough on their own in English text.
ENGLISH_WORDS = {'An', 'Long', 'Tan', 'Van', 'Son', 'Hang', 'Man', 'Mai', 'Ha', 'Chi', 'Na', 'Vi', 'Ly', 'My', 'Thu', 'Hoa',
                 'Phi', 'Kim', 'Tri', 'Cat', 'Hue', 'Lam', 'Lan', 'Sang', 'Nga', 'Dong', 'Quang', 'Hong', 'Gia', 'Kha'}
# Words that turn a following name into a place, street, school, company or event.
NOT_A_PERSON_BEFORE = re.compile(
    r'(?<![\w])(?:đường|phố|ngõ|ngách|hẻm|kiệt|quận|q\.|phường|p\.|huyện|xã|thị\s+xã|thị\s+trấn|tỉnh|thành\s+phố|tp\.?|thôn|'
    r'làng|ấp|khu|khu\s+phố|tòa\s+nhà|chung\s+cư|cầu|chợ|bến|sông|núi|hồ|đảo|trường|thpt|thcs|th|đại\s+học|'
    r'học\s+viện|bệnh\s+viện|bv|công\s+ty|cty|tập\s+đoàn|ngân\s+hàng|nhà\s+thờ|chùa|đền|lăng|tượng|quảng\s+trường|'
    r'công\s+viên|sân|giải|cúp|giải\s+thưởng|tác\s+phẩm|phim|sách|bài|street|road|st\.|district|ward|city|school|university|'
    r'(?<!hôm\s)(?<!hom\s)qua|ga|tại|ở|vào|giới\s+tính|sex|gender|quốc\s+tịch|nationality|rẽ|quẹo|góc|ngã\s+tư|ngã\s+ba|tiệm|quán|nhà\s+hàng|khách\s+sạn|hotel|cafe|café|chuyên|'
    r'quầy(?:\s+thuốc)?|nhà\s+thuốc|xây\s+dựng|công\s+nghệ|thương\s+mại|dịch\s+vụ|đầu\s+tư|sản\s+xuất|du\s+lịch|'
    r'vận\s+tải|bất\s+động\s+sản|truyền\s+thông|thực\s+phẩm|cơ\s+khí|nội\s+thất|kiến\s+trúc|xuất\s+nhập\s+khẩu|'
    r'(?:công\s+ty|cty)\s+(?:tnhh|cp|cổ\s+phần|mtv|tnhh\s+mtv)|tieu\s+hoc|tiểu\s+học|mầm\s+non|trung\s+tâm|tòa|toà|'
    r'nhà\s+sách|nhà\s+văn\s+hóa|siêu\s+thị|mall|tower|building|plaza|center|centre|park|hall|room|phòng\s+họp|'
    r'dự\s+án|project|app|team\s+\w+)[\s.,:]*$|\b\d+[A-Za-z]?(?:/\d+)*\s+$', re.I)
PLACES = {'Hà Nội', 'Hà Giang', 'Hà Nam', 'Hà Tĩnh', 'Hà Đông', 'Cao Bằng', 'Lâm Đồng', 'Hồ Chí Minh', 'Thái Bình',
          'Thái Nguyên', 'Lai Châu', 'Hồ Gươm', 'Hồ Tây', 'Phan Thiết', 'Phan Rang', 'Lê Lợi', 'Trần Hưng Đạo',
          'Lý Thường Kiệt', 'Hai Bà Trưng', 'Nguyễn Huệ', 'Lê Duẩn', 'Nguyễn Trãi', 'Lê Lai', 'Quang Trung',
          'Phạm Văn Đồng', 'Võ Văn Kiệt', 'Mai Châu', 'Hà Tiên', 'Châu Đốc', 'Tây Ninh', 'Giang Nam',
          # provinces, cities and districts whose words are also given names (v4.2)
          'An Giang', 'Bình Dương', 'Bình Định', 'Bình Phước', 'Bình Thuận', 'Hải Dương', 'Hải Phòng', 'Hòa Bình',
          'Hưng Yên', 'Khánh Hòa', 'Kiên Giang', 'Long An', 'Nam Định', 'Ninh Bình', 'Ninh Thuận', 'Phú Thọ', 'Phú Yên',
          'Quảng Bình', 'Quảng Nam', 'Quảng Ngãi', 'Quảng Ninh', 'Quảng Trị', 'Thanh Hóa', 'Thừa Thiên', 'Tiền Giang',
          'Trà Vinh', 'Tuyên Quang', 'Vĩnh Long', 'Vĩnh Phúc', 'Yên Bái', 'Đồng Nai', 'Đồng Tháp', 'Hậu Giang', 'Bạc Liêu',
          'Bà Đen', 'Bà Chiểu', 'Bà Rịa', 'Bà Nà', 'Bà Điểm', 'Bà Triệu', 'Bà Huyện Thanh Quan', 'Ông Ích Khiêm',
          'Cà Mau', 'Cần Thơ', 'Đà Nẵng', 'Đà Lạt', 'Nha Trang', 'Hạ Long', 'Vũng Tàu', 'Phú Quốc', 'Hội An', 'Huế',
          'Bắc Ninh', 'Bắc Giang', 'Thái Nguyên', 'Lạng Sơn', 'Sơn La', 'Điện Biên', 'Lào Cai', 'Gia Lai', 'Kon Tum',
          'Tân Bình', 'Tân Phú', 'Bình Thạnh', 'Bình Tân', 'Phú Nhuận', 'Thủ Đức', 'Bình Chánh', 'Hoàng Mai', 'Long Biên',
          'Thanh Xuân', 'Hà Đông', 'Ba Đình', 'Tây Hồ', 'Đống Đa', 'Hoàn Kiếm', 'Cầu Giấy', 'Gia Lâm', 'Đông Anh',
          'Sóc Sơn', 'Mỹ Đình', 'Tân Định', 'Bến Nghé', 'Bến Thành', 'Thảo Điền', 'An Phú', 'Phú Mỹ', 'Tân Hưng',
          'Sơn Trà', 'Hải Châu', 'Thanh Khê', 'Ngũ Hành Sơn', 'Liên Chiểu', 'Cẩm Lệ', 'Hòa Vang', 'Ninh Kiều', 'Lê Chân',
          'Ngô Quyền', 'Hồng Bàng', 'Kiến An', 'Đồ Sơn', 'Cát Bà', 'Sa Pa', 'Mộc Châu', 'Tam Đảo', 'Bà Nà', 'Mỹ Tho',
          'Biên Hòa', 'Thủ Dầu Một', 'Long Xuyên', 'Rạch Giá', 'Quy Nhơn', 'Tuy Hòa', 'Phan Rang', 'Bảo Lộc', 'Buôn Ma',
          'Đông Hà', 'Đồng Hới', 'Vinh', 'Hà Tây', 'Ninh Hòa', 'Cam Ranh', 'Tam Kỳ', 'Hội An', 'Hưng Thịnh', 'Minh Phát',
          'Sài Gòn', 'Việt Nam', 'Hoa Kỳ', 'Thái Lan', 'Trung Quốc', 'Hàn Quốc', 'Nhật Bản', 'Tân Sơn Nhất', 'Nội Bài',
          'Long Thành', 'Đông Xuân', 'Bến Thành', 'Hồng Hà', 'Quốc Tử Giám', 'Văn Miếu', 'Vạn Phúc', 'Thanh Trì',
          'Thường Tín', 'Hoài Đức', 'Đan Phượng', 'Quốc Oai', 'Thạch Thất', 'Phúc Thọ', 'Ba Vì', 'Mê Linh', 'Định Công',
          'Phương Mai', 'Quang Trung', 'Kim Liên', 'Kim Mã', 'Văn Chương', 'Hàng Bạc', 'Hàng Xanh', 'Phù Đổng', 'Gò Vấp',
          'Ngọc Hà', 'Đội Cấn', 'Kim Ngưu', 'Trung Hòa', 'Yên Hòa', 'Dịch Vọng', 'Quan Hoa', 'Nghĩa Đô', 'Xuân Thủy',
          'Hoàng Quốc Việt', 'Trường Chinh', 'Trường Sơn', 'Hùng Vương', 'Tôn Đức Thắng', 'Lý Tự Trọng', 'Pasteur',
          'Thăng Long', 'Phú Lộc', 'Ngọc Lặc', 'Như Thanh', 'Diễn Châu', 'Yên Thành', 'Quỳnh Lưu', 'Thạch Hà', 'Hương Sơn',
          'Hồng Lĩnh', 'Kỳ Anh', 'Thanh Hà', 'Kinh Môn', 'Chí Linh', 'Cẩm Phả', 'Uông Bí', 'Móng Cái', 'Đông Triều'}
FOLDED_PLACES = {''.join(c for c in unicodedata.normalize('NFD', p) if not unicodedata.combining(c)).replace('đ', 'd').replace('Đ', 'D')
                 for p in PLACES} | {'Ho Chi Minh', 'Ha Noi', 'Hanoi', 'Saigon', 'Da Nang', 'Can Tho', 'Hai Phong', 'Nha Trang',
                                      'Ha Long', 'Hoi An', 'Hue', 'Da Lat', 'Vung Tau', 'Phu Quoc', 'Sa Pa', 'Ninh Binh',
                                      'Binh Duong', 'Dong Nai', 'Long An', 'Quang Ninh', 'Thanh Hoa', 'Ben Thanh', 'Tan Binh',
                                      'Binh Thanh', 'Phu Nhuan', 'Thu Duc', 'Tan Son Nhat', 'Noi Bai', 'Hoan Kiem',
                                      'Ba Dinh', 'Cau Giay', 'Dong Da', 'Tay Ho', 'Hai Ba Trung', 'Long Bien', 'Ben Nghe',
                                      'Thao Dien', 'An Phu', 'Phu My Hung', 'Viet Nam', 'Vietnam', 'Hai Chau', 'Son Tra'}
TITLE_BEFORE = re.compile(r'(?<![\w])(?:anh|chị|chi|ông|bà|em|cô|chú|bác|thầy|thay|bạn|cháu|cụ|dì|mợ|liên\s+hệ|gặp|nhờ|'
                          r'bs\.?|ths\.?|ts\.?)\s+$', re.I)
TITLE_WORDS = {'Anh', 'Chị', 'Ông', 'Bà', 'Em', 'Cô', 'Chú', 'Bác', 'Thầy', 'Bạn', 'Cháu', 'Cụ', 'Dì', 'Gửi', 'Mời', 'Cảm', 'Chúc',
               'Bé', 'Mẹ', 'Bố', 'Ba', 'Má', 'Con', 'Sếp', 'Kính', 'Thân', 'Nhờ', 'Hỏi', 'Nhắn', 'Báo', 'Hẹn', 'Gặp'}
# A title or role noun before a name: "Chị Hải Yến", "shipper Hà Văn Tiến", "Driver Sang", "tổng đài viên Minh Thư".
TITLES = (r'anh|chị|chi|ông|ong|bà|em|cô|chú|chu|bác|bac|thầy|thay|bạn|cháu|chau|cụ|dì|mợ|bé|mẹ|bố|má|sếp|vợ|chồng|'
          r'liên\s+hệ|lien\s+he|gặp|nhờ|nho|hỏi|nhắn(?:\s+tin\s+cho|\s+cho)?|báo(?:\s+cho)?|gọi(?:\s+cho)?|inbox|ib|'
          r'mr\.?|mrs\.?|ms\.?|miss|mx\.?|sir|madam|'
          r'bs\.?|ths\.?|ts\.?|pgs\.?|gs\.?|bác\s+sĩ|luật\s+sư|kỹ\s+sư|nhà\s+văn|nhà\s+báo|đồng\s+chí|'
          r'shipper|tài\s+xế|lái\s+xe|bác\s+tài|xe\s+ôm|khách\s+hàng|bệnh\s+nhân|người\s+bệnh|học\s+sinh|sinh\s+viên|'
          r'học\s+viên|giáo\s+viên|thầy\s+giáo|cô\s+giáo|nhân\s+viên(?:\s+(?:giao\s+hàng|thu\s+ngân|kỹ\s+thuật|bán\s+hàng|'
          r'tư\s+vấn|kinh\s+doanh|lễ\s+tân|bảo\s+vệ))?|tổng\s+đài\s+viên|thủ\s+quỹ|kế\s+toán|thu\s+ngân|điều\s+dưỡng|'
          r'hộ\s+lý|độc\s+giả|ứng\s+viên|phóng\s+viên|chủ\s+nhà|'
          r'đầu\s+mối|thí\s+sinh|hành\s+khách|team\s+lead|leader|stylist|mentor|intern|coach|teacher|tutor|driver|'
          r'courier|customer|client|patient|student|recruiter|agent|speaker|host|guide|tour\s+guide|interviewer|nominee|'
          r'supplier|vendor|uncle|aunt|auntie|nanny|landlord|tenant|candidate|applicant|'
          r'accountant|cashier|receptionist|photographer|chef')
EN_TITLES = re.compile(r'(?:mr\.?|mrs\.?|ms\.?|miss|mx\.?|driver|courier|customer|client|patient|student|recruiter|agent|speaker|host|guide|interviewer|'
                       r'nominee|supplier|vendor|uncle|aunt|auntie|nanny|landlord|tenant|candidate|applicant|coach|teacher|'
                       r'tutor|mentor|intern|team\s+lead|accountant|cashier|receptionist|photographer|chef)$', re.I)
TSYL = f'[{UP}][{LOW}]{{0,11}}'
TITLE_NAME = re.compile(f'(?<![\\w@])((?:{TITLES}))[ \\t]+(?-i:({TSYL}(?:[ \\t]+{TSYL}){{0,3}}))(?![{LOW}\\w])', re.I)
# Weaker cues: "cho Hằng", "nhà Khánh", "của Oliver", "tên Khải", "từ Peter". Only a given name or a foreign name follows.
WEAK_CUE = re.compile(f'(?<![\\w])(?:cho|của|nhà|tên|với|từ|bởi|đến|tới)[ \\t]+(?-i:({TSYL}(?:[ \\t]+{TSYL}){{0,2}}))(?![{LOW}\\w])',
                      re.I)
# Capitalised foreign words that are places, brands or products, not names.
NOT_FOREIGN = set('''Singapore Sydney Bangkok Tokyo Seoul Osaka London Paris Berlin Melbourne Shanghai Shenzhen Hong Kong Taipei
Dubai Jakarta Manila Kuala Lumpur Phnom Penh Vientiane Yangon Delhi Mumbai Toronto Vancouver California Texas Australia Canada
Japan Korea China Thailand Malaysia Indonesia Philippines Cambodia Laos Germany France Italy Spain Russia America Europe Asia
Viettel Vinamilk Vinfast VinFast Vingroup Vinhomes Vietjet Bamboo Grab Gojek Be Shopee Lazada Tiki Sendo Momo MoMo ZaloPay VNPay
Zalo Facebook Google Microsoft Apple Samsung Oppo Xiaomi Huawei Sony Canon Toyota Honda Yamaha Ford Hyundai Kia Mercedes BMW
Netflix Spotify YouTube TikTok Instagram Twitter LinkedIn Slack Jira Figma Notion Canva Excel Word PowerPoint Teams Zoom
Vietcombank Techcombank Agribank Vietinbank BIDV ACB MB Sacombank VPBank TPBank HDBank SHB VIB OCB SeABank Eximbank PayPal
Visa Mastercard Amazon Alibaba Starbucks Highlands Phúc Long Circle Ministop Lotte Aeon Coopmart WinMart Bách Hóa Xanh
FPT VNG VNPT Mobifone Vinaphone EVN Petrolimex Sabeco Heineken Tiger Masan Unilever Nestle Pepsi Coca Cola KFC Lotteria
Jollibee McDonald Pizza Hut Domino Gong Cha Phê La Katinat Trung Nguyên Grab Bike Express Office Team Sales Marketing Design
Product Engineering Finance Legal Admin HR IT QA Ops Support Online Offline Demo Sprint Release Deadline Meeting Workshop
Weekend Monday Tuesday Wednesday Thursday Friday Saturday Sunday Christmas Noel Tet Halloween Valentine'''.split())
LIST_CUE = re.compile(r'(?<![\w])(?:gồm(?:\s+có)?|bao\s+gồm|including|members?|attendees?|participants?|thành\s+viên|'
                      r'người\s+tham\s+(?:dự|gia)|guest\s+list|guests|team|nhóm|students|học\s+sinh|cc|to)\s*:?[ \t]+', re.I)
FOLD_SYL = "[A-Z][a-z]{0,6}"
TITLE_NAME_FOLDED = re.compile(f'(?<![\\w@])((?:{TITLES}))[ \\t]+(?-i:({FOLD_SYL}(?:[ \\t]+{FOLD_SYL}){{0,3}}))(?![\\w])', re.I)
# Lower-case vocatives in chat: "bạn hoàng ơi", "a nam ơi", "@tú".
VOCATIVE = re.compile(f'(?<![\\w])(anh|chị|chi|em|bạn|ban|cô|chú|bác|a|c|e|gửi|gui|nhắn|nhan|cho|hỏi|hoi)[ \\t]+([{LOW}]{{2,7}})'
                      r'(?=[ \t]*(?:ơi|oi|,|giúp|giup|chưa|chua|check|nhé|nhe|nha|ạ|à|đi|với|voi)(?![\w]))')
# Given names in a row: two or three capitalised syllables.
GIVEN_RUN = re.compile(f'(?<![{UP}{LOW}\\w])({SYL}(?:[ \\t]+{SYL}){{1,2}})(?![{LOW}\\w])')
LIST_SEP = re.compile(r"[ \t]*(?:,|;|/|[ \t](?:và|va|and|&|với|voi|or|hoặc|cùng)(?=[ \t]))[ \t]*", re.I)
LIST_ITEM = re.compile(f"(?-i:([{UP}][{LOW}a-z'\\-]*(?:[ \\t]+[{UP}][{LOW}a-z'\\-]*){{0,2}}))(?![\\w])")
LIST_FOLLOW = re.compile(r"[ \t]*(?:[,;.!?)\n]|$|[ \t]\(|[ \t][–—-][ \t]|[ \t](?:và|va|and|&|với|voi|or|hoặc|cùng)[ \t])", re.I)
NOT_LIST = {'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday',
            'Sunday', 'Thứ', 'Chủ', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Tháng',
            'Vietnam', 'Việt', 'English', 'Tiếng', 'The', 'This', 'That', 'And', 'Or', 'But', 'If', 'Our', 'Your', 'My', 'We',
            'I', 'You', 'He', 'She', 'They', 'It', 'Please', 'Pls', 'Thanks', 'Hi', 'Hello', 'Dear', 'Ok', 'OK', 'Yes', 'No',
            'Sáng', 'Chiều', 'Tối', 'Trưa', 'Hôm', 'Ngày', 'Mai', 'Nay', 'Ai', 'Mình', 'Tôi', 'Em', 'Anh', 'Chị', 'Bạn',
            'Senior', 'Junior', 'Manager', 'Head', 'Director', 'Lead', 'Officer', 'Engineer', 'University', 'College',
            'School', 'Corp', 'Company', 'Ltd', 'Inc', 'Group', 'Bank', 'Hospital', 'Office', 'Department', 'Phòng', 'Ban',
            'Công', 'Trường', 'Ngân', 'Bệnh', 'Hội', 'Sở', 'Bộ', 'Cục', 'Viện', 'Trung', 'Chi', 'Tổng', 'Giám', 'Trưởng',
            'Phó', 'Chủ', 'Bí', 'Thư', 'Kế', 'Hành', 'Kinh', 'Nhân', 'Tài', 'Phụ', 'Số', 'Bên', 'Chức', 'Người', 'Địa',
            'Điện', 'Email', 'Mã', 'Họ', 'Tên', 'Lớp', 'Khoa', 'Quầy', 'Nhà', 'Cửa', 'Tiệm', 'Quán', 'Ghi', 'Nội', 'Lý',
            'Best', 'Regards', 'Cheers', 'Sincerely', 'Thanks', 'Thank', 'Trân', 'Thân'}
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
    r'chủ\s+tài\s+khoản|ho\s+(?:va\s+)?ten|nguoi\s+lien\s+he)(?:[ \t]*/[ \t]*(?:full\s+name|name))?(?:\*\*)?[ \t]*[:|]'
    r'[ \t]*\n?[ \t]*(?:\*\*)?[ \t]*'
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
HOTLINE = re.compile(r'(?<![\w+.])(?:1800|1900)(?:[ .\-]?\d){4,6}(?![\w])')
NOT_PHONE_CUE = re.compile(r'(?<![\w])(?:mật\s+khẩu|mat\s+khau|password|pass|wifi|wi-fi|pin|otp|mã|ma|số\s+đơn|đơn\s+hàng|hợp\s+đồng|hop\s+dong|hóa\s+đơn|hoa\s+don|vận\s+đơn|order|invoice|tracking|ref|'
                           r'stk|mst|cccd|cmnd|tài\s+khoản|tai\s+khoan|account|id)\b[^\d\n]{0,15}$', re.I)
ANY_NUMBER = re.compile(r'(?<![\w+])\+?\d(?:[ .\-]?\d){7,10}(?![\w])')

PROVINCES = {'001', '002', '004', '006', '008', '010', '011', '012', '014', '015', '017', '019', '020', '022', '024',
             '025', '026', '027', '030', '031', '033', '034', '035', '036', '037', '038', '040', '042', '044', '045',
             '046', '048', '049', '051', '052', '054', '056', '058', '060', '062', '064', '066', '067', '068', '070',
             '072', '074', '075', '077', '079', '080', '082', '083', '084', '086', '087', '089', '091', '092', '093',
             '094', '095', '096'}
GAP = r'[^\d\n]{0,25}?'
# ID cards ("CĂN CƯỚC CÔNG DÂN ... Số / No.: 001095012345"): the number's own label is only "Số / No."
CARD_DOC = re.compile(r'(?i)căn\s+cước|can\s+cuoc|cccd|chứng\s+minh\s+nhân\s+dân|citizen\s+identity|identity\s+card')
CARD_NUMBER = re.compile(r'(?i)(?<![\w])(?:số|so|no\.?)[ \t]*(?:/[ \t]*no\.?)?[ \t]*:?[ \t]*(?<!\d)(\d{12})(?![\d\w])')
CUED = [
    ('NATIONAL_ID', re.compile(r'(?:cccd|cmnd|cmtnd|căn\s+cước(?:\s+công\s+dân)?|can\s+cuoc|chứng\s+minh\s+(?:nhân\s+dân|thư)|'
                               r'số\s+định\s+danh(?:\s+cá\s+nhân)?|national\s+id(?:\s+(?:no\.?|number))?|id\s+card(?:\s+no\.?)?)'
                               + GAP + r'(?<!\d)(\d{3}[ .]?\d{3}[ .]?\d{3}(?:[ .]?\d{3})?)(?![\d\w])', re.I), 'rule:national-id-cue'),
    ('TAX_ID', re.compile(r'(?:mst|mã\s+số\s+thuế|ma\s+so\s+thue|tax\s+(?:id|code|number))' + GAP +
                          r'(?<!\d)(\d{10}(?:-\d{3})?)(?![\d\w])', re.I), 'rule:tax-id-cue'),
    ('PASSPORT', re.compile(r'(?:hộ\s+chiếu|ho\s+chieu|passport(?:\s+(?:no\.?|number))?)' + GAP +
                            r'(?<![\w])([A-Z]{1,2}\d{6,8})(?![\w])', re.I), 'rule:passport-cue'),
    ('BANK_ACCOUNT', re.compile(r'(?<![\w])(?:stk|số\s+tài\s+khoản|so\s+tai\s+khoan|tài\s+khoản|tai\s+khoan|tk|acc|a/c|'
                                r'account(?:\s+(?:no\.?|number))?|bank\s+account)(?![\w])' + GAP +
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
    for m in HOTLINE.finditer(text):
        if not NOT_PHONE_CUE.search(text[max(0, m.start() - 30):m.start()]):
            found.append(Candidate(m.start(), m.end(), 'PHONE', ('rule:phone-hotline',)))
    taken = [(c.start, c.end) for c in found]
    for m in ANY_NUMBER.finditer(text):
        if any(a < m.end() and m.start() < b for a, b in taken):
            continue
        if 8 <= len(_digits(m.group())) <= 11 and PHONE_CUE.search(text[max(0, m.start() - 40):m.start()]) and \
                not NOT_PHONE_CUE.search(text[max(0, m.start() - 30):m.start()]):
            found.append(Candidate(m.start(), m.end(), 'PHONE', ('rule:phone-vn-cue',)))
    return found


def identifiers(text):
    found = []
    if CARD_DOC.search(text):
        for m in CARD_NUMBER.finditer(text):
            if m.group(1)[:3] in PROVINCES:
                found.append(Candidate(m.start(1), m.end(1), 'NATIONAL_ID', ('rule:national-id-card',)))
    for label, pattern, detector in CUED:
        for m in pattern.finditer(text):
            value = m.group(1)
            if label == 'NATIONAL_ID':
                d = _digits(value)
                if len(d) not in (9, 12) or (len(d) == 12 and d[:3] not in PROVINCES):
                    continue
            if label == 'BANK_ACCOUNT':
                if not 7 <= len(_digits(value)) <= 19:
                    continue
                if re.search(r'(?i)phone|điện\s+thoại|sđt|sdt|tel|mobile|hotline|zalo', text[m.start():m.start(1)]):
                    continue  # "account manager, phone 903-848-3031"
                if vn_phone_valid(value) and re.search(r'(?i)zalo|momo|sđt|sdt|điện\s+thoại|phone|ví', text[max(0, m.start() - 30):m.start(1)]):
                    continue
            found.append(Candidate(m.start(1), m.end(1), label, (detector,)))
    return found


def _fold(word):
    return ''.join(c for c in unicodedata.normalize('NFD', word) if not unicodedata.combining(c)).replace('đ', 'd').replace('Đ', 'D')


def _is_name(words):
    first = words[0]
    if len(words) >= 2 and words[1] in NOT_SECOND:
        return False
    if first in SURNAMES and not ' '.join(words).isascii():
        if first in RARE_SURNAMES:  # "Kim Chi", "An Toàn": need a middle name or three syllables
            return words[1] not in RARE_NOT_SECOND and (len(words) >= 3 or words[1] in ('Văn', 'Thị'))
        return len(words) >= 2
    folded = [_fold(w) for w in words]
    if folded != words:  # has diacritics but no known surname, unless OCR lost the surname's marks ("NGUYEN VÂN THU")
        return _fold(first) == first and first in FOLDED_SURNAMES and first not in SHORT_FOLDED and len(words) >= 2
    if first in FOLDED_SURNAMES:
        if first in SHORT_FOLDED:
            return len(words) >= 3 and words[1] in MIDDLE
        return len(words) >= 2
    return False


def _place(value):
    return value in PLACES or value.isascii() and value in FOLDED_PLACES


WEAK_BEFORE = re.compile(r'(?<![\w])(?:chi\s+nhánh|cn|phòng|ban)[\s.,:]*$', re.I)  # block two-syllable runs only
PLACE_BEFORE_TITLE = re.compile(r'(?<![\w])(?:chợ|núi|đường|phố|cầu|bến|tiệm(?:\s+\w+)?|quán(?:\s+\w+)?|nhà\s+hàng|đền|chùa|miếu|lăng|'
                                r'phường|quận|huyện|xã|tỉnh|sân|trường|street|road)[\s.,:]*$', re.I)
TITLE_STOP = {'Team', 'All', 'Everyone', 'Các', 'Mọi', 'Ban', 'Phòng', 'Công', 'Khách', 'Nhóm', 'Lớp', 'Hội', 'Sở', 'Thầy',
              'Cô', 'Bạn', 'Em', 'Anh', 'Chị'}


def is_given_run(words, english=False):
    """Two or three common given-name syllables ("Bảo Long", "Ngoc Bich") that are no known place."""
    if not 2 <= len(words) <= 3 or _place(' '.join(words)):
        return False
    if all(w in GIVEN for w in words):
        return not english or any(_fold(w) != w for w in words)
    if all(_fold(w) == w and w in GIVEN_FOLDED for w in words):
        return not all(w in ENGLISH_WORDS for w in words)
    return False


def _blocked(text, start, value):
    if _place(value) or any(value.startswith(p + ' ') for p in PLACES):
        return True
    return bool(NOT_A_PERSON_BEFORE.search(text[max(0, start - 30):start]))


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


def _title_names(text, strict):
    """Names after a title or a role noun. In English paragraphs only after English role nouns."""
    found = []
    for pattern in (TITLE_NAME, TITLE_NAME_FOLDED):
        for m in pattern.finditer(text):
            title = m.group(1)
            if strict and not EN_TITLES.match(title):
                continue
            words = m.group(2).split()
            while len(words) > 1 and (words[-1] in TITLE_STOP and words[-1] not in ('Anh', 'Em') or words[-1] in NOT_NAMES
                                      and words[-1] not in ('Anh', 'Em', 'Quý')):
                words.pop()
            if not words or words[0] in TITLE_STOP or words[0] in TITLE_WORDS and len(words) == 1:
                continue
            value = ' '.join(words)
            if text[m.start(2):m.start(2) + len(value)] != value:
                continue
            before = text[max(0, m.start(1) - 30):m.start(1)]
            if PLACE_BEFORE_TITLE.search(before) or re.search(f'(?<![{UP}{LOW}\\w])[{UP}][{LOW}]*[ \\t]+$', before) and \
                    title[0].isupper():
                continue  # "chợ Bà Chiểu", "Đường Hai Bà Trưng"
            if EN_TITLES.match(title) and not re.match(r'(?i)m[rs]|mrs|miss|mx', title) and \
                    (words[0] in NOT_FOREIGN or text[m.start(2) + len(value):m.start(2) + len(value) + 1] == ':'):
                continue
            title_text = title[0].upper() + title[1:]
            if _place(value) or _place(f'{title_text} {value}') or _blocked(text, m.start(2), value):
                continue
            if len(words) == 4 and not _is_name(words):  # a long run needs a surname
                continue
            found.append(Candidate(m.start(2), m.start(2) + len(value), 'PERSON', ('rule:name-title-vi',)))
    return found


def names(text, recall=False, strict=False):
    """strict (English paragraphs): field labels, surname-led full names, names in capitals, names after
    English role nouns and folded given names."""
    found = []
    for m in FIELD_NAME.finditer(text):
        found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-field-vi',)))
    pattern = re.compile(f'(?<![{UP}{LOW}\\w])({NAME})(?![{LOW}\\w])')
    for m in pattern.finditer(text):
        words = m.group(1).split()
        start = m.start(1)

        def drop_first():
            nonlocal start
            gap = len(text[start + len(words[0]):]) - len(text[start + len(words[0]):].lstrip(' \t'))
            start += len(words[0]) + gap
            words.pop(0)
        while len(words) > 1 and words[0] in TITLE_WORDS:
            drop_first()
        # "Driver Ho Van Phuoc", "Courier Hoang Van Duc": drop leading words until a surname
        while len(words) > 2 and words[0] not in SURNAMES and words[0] not in FOLDED_SURNAMES:
            drop_first()
        while len(words) > 2 and words[-1] in {'Hôm', 'Ngày', 'Tháng', 'Năm', 'Chị', 'Xin', 'Cảm'}:
            words.pop()
        if len(words) > 2 and words[-1] == 'Trân' and re.match(r'\s+trọng', text[start + len(' '.join(words)):]):
            words.pop()
        value = ' '.join(words)
        if len(words) == 1 or not _is_name(words) or _blocked(text, start, value) or \
                len(words) == 2 and WEAK_BEFORE.search(text[max(0, start - 15):start]):
            continue
        end = start + len(value) if text[start:start + len(value)] == value else m.end(1)
        found.append(Candidate(start, end, 'PERSON', ('rule:name-vi',)))
    if not strict:  # English paragraphs are left to the English model
        found += _title_names(text, strict)
    # given names in a row: "Bảo Long đi học", "Daily report from Hoai Nam"
    for m in GIVEN_RUN.finditer(text):
        words = m.group(1).split()
        while words and (words[0] in TITLE_WORDS or words[0] in NOT_LIST):
            words.pop(0)
        if not words:
            continue
        value = ' '.join(words)
        a = m.end(1) - len(value)
        after = text[m.end(1):m.end(1) + 2]
        if re.match(r'[ \t]+[A-Z' + UP + ']', after) or re.search(f'(?<![{UP}{LOW}\\w])[{UP}][{LOW}]*[ \\t]+$', text[max(0, a - 15):a]):
            continue  # part of a longer proper noun ("Công ty Minh Phát Long", "Hội An Bình")
        if WEAK_BEFORE.search(text[max(0, a - 15):a]):
            continue
        if is_given_run(words, english=strict) and not _blocked(text, a, value):
            found.append(Candidate(a, m.end(1), 'PERSON', ('rule:name-given-vi',)))
    # names in capitals on forms: "NGUYỄN THỊ THU TRANG", "PHAM THI NGOC ANH", "chu TK TRAN MINH QUAN"
    for m in CAPS_NAME.finditer(text):
        raw = m.group(1).split()
        a = m.start(1)
        while len(raw) > 2 and raw[0].rstrip('.:') in ('TK', 'STK', 'CTK', 'SĐT', 'SDT', 'MR', 'MRS', 'MS', 'DR', 'ÔNG',
                                                         'BÀ', 'ONG', 'BA'):  # "chu TK TRAN MINH QUAN"
            a = text.index(raw[1], a + len(raw[0]))
            raw.pop(0)
        if _is_name([w.capitalize() for w in raw]):
            found.append(Candidate(a, m.end(1), 'PERSON', ('rule:name-caps-vi',)))
    if strict:
        return _dedupe(found)
    found += greeting_names(text)
    # weaker cues: "cho Hằng", "nhà Khánh", "của Oliver", "tên Khải"
    for m in WEAK_CUE.finditer(text):
        words = m.group(1).split()
        while words and (words[-1] in TITLE_STOP or words[-1] in NOT_LIST):
            words.pop()
        if not words or words[0] in TITLE_WORDS or words[0] in NOT_LIST or words[0] in NOT_NAMES:
            continue
        value = ' '.join(words)
        foreign_ok = m.group(0).split()[0].lower() in ('của', 'tên', 'từ', 'cho', 'bởi') and value not in NOT_FOREIGN and \
            looks_foreign(value) and len(value) >= 3
        ok = (len(words) == 1 and (words[0] in GIVEN and len(words[0]) >= 2 or foreign_ok)) or \
            is_given_run(words) or _is_name(words) or len(words) > 1 and foreign_ok
        if ok and not _place(value) and not _blocked(text, m.start(1), value):
            found.append(Candidate(m.start(1), m.start(1) + len(value), 'PERSON', ('rule:name-cue-vi',)))
    # self-introduction: "mình là Hưng", "em la Hoa", "tôi tên Lan"
    for m in SELF_INTRO.finditer(text):
        if not _blocked(text, m.start(1), m.group(1)) and m.group(1).split()[0] not in TITLE_STOP:
            found.append(Candidate(m.start(1), m.end(1), 'PERSON', ('rule:name-intro-vi',)))
    # lower-case vocatives in chat: "bạn hoàng ơi"
    for m in VOCATIVE.finditer(text):
        cue, word = m.group(1).lower(), m.group(2)
        if word in ('minh', 'ban', 'em', 'anh', 'chi', 'nay', 'mai', 'nao', 'ai', 'gi', 'luon', 'ngay', 'xem', 'roi') or \
                cue in ('cho', 'hỏi', 'hoi') and word.isascii():
            continue  # "cho minh" is "cho mình", not a name
        if word.capitalize() in GIVEN or word.isascii() and cue in ('anh', 'chị', 'chi', 'bạn', 'ban', 'a', 'c', 'gửi', 'gui') \
                and word.capitalize() in GIVEN_FOLDED:
            found.append(Candidate(m.start(2), m.end(2), 'PERSON', ('rule:name-vocative-vi',)))
    if recall:  # repeat given names already found elsewhere in the text
        given = {text[c.start:c.end].split()[-1] for c in found if c.label == 'PERSON'}
        for g in given:
            for m in re.finditer(f'(?<![{UP}{LOW}\\w]){re.escape(g)}(?![{LOW}\\w])', text):
                found.append(Candidate(m.start(), m.end(), 'PERSON', ('rule:name-propagation-vi',)))
    return _dedupe(found)


def list_names(text, spans):
    """Capitalised items in a list next to a known name: "Phuong, Alex, Tùng và Hannah"."""
    persons = [(c.start, c.end) for c in spans if c.label == 'PERSON' and len(text[c.start:c.end].split()) <= 3]
    taken = [(c.start, c.end) for c in spans]
    added, frontier = [], list(persons)
    # "Nhóm mình gồm Phuong, Alex, Tùng và Hannah": the first item after a list cue, when a second item follows
    for m in LIST_CUE.finditer(text):
        item = LIST_ITEM.match(text, m.end())
        if item and LIST_SEP.match(text, item.end(1)) and LIST_ITEM.match(text, LIST_SEP.match(text, item.end(1)).end()):
            _try_item(text, item.start(1), item.end(1), taken, added, frontier)
    while frontier:
        a, b = frontier.pop()
        # next item
        sep = LIST_SEP.match(text, b)
        if sep:
            item = LIST_ITEM.match(text, sep.end())
            if item:
                _try_item(text, item.start(1), item.end(1), taken, added, frontier)
        # previous item
        head = text[max(0, a - 40):a]
        m = re.search(f"(?<![\\w])(?-i:([{UP}][{LOW}a-z'\\-]*(?:[ \\t]+[{UP}][{LOW}a-z'\\-]*){{0,2}}))" + LIST_SEP.pattern + '$',
                      head, re.I)
        if m:
            s0 = a - len(head) + m.start(1)
            _try_item(text, s0, s0 + len(m.group(1)), taken, added, frontier)
    return added


def _try_item(text, a, b, taken, added, frontier):
    words = text[a:b].split()
    while words and (words[0] in NOT_LIST or words[0] in TITLE_WORDS or words[0] in NOT_NAMES):
        a += len(words[0]) + (len(text[a + len(words[0]):]) - len(text[a + len(words[0]):].lstrip(' \t')))
        words.pop(0)
    if not words:
        return
    value = ' '.join(words)
    b = a + len(value)
    if any(w in NOT_LIST or w in NOT_NAMES or (w.isupper() and len(w) > 1) for w in words):
        return
    if _place(value) or _blocked(text, a, value) or any(x < b and a < y for x, y in taken):
        return
    if not LIST_FOLLOW.match(text, b) or re.match(r'[ \t]*:', text[b:b + 2]):
        return
    taken.append((a, b))
    added.append(Candidate(a, b, 'PERSON', ('rule:name-list',)))
    frontier.append((a, b))


def propagate(text, spans):
    """Repeat names found elsewhere in the same text. A one-word name is not repeated at a sentence start."""
    taken = [(c.start, c.end) for c in spans]
    added = []
    values = {text[c.start:c.end] for c in spans if c.label == 'PERSON' and not text[c.start:c.end].islower()}
    for value in sorted(values, key=len, reverse=True):
        if len(value) < 2 or value in NOT_LIST or value in NOT_NAMES:
            continue
        for m in re.finditer(f'(?<![{UP}{LOW}\\w@.]){re.escape(value)}(?![{LOW}\\w@])', text):
            if any(x < m.end() and m.start() < y for x, y in taken):
                continue
            if ' ' not in value and re.search(r'(?:^|[.!?:\n]\s*)$', text[max(0, m.start() - 3):m.start()]):
                continue
            if _blocked(text, m.start(), value):
                continue
            taken.append((m.start(), m.end()))
            added.append(Candidate(m.start(), m.end(), 'PERSON', ('rule:name-repeat',)))
    return added


def _dedupe(spans):
    kept = []
    for s in sorted(spans, key=lambda c: (-(c.end - c.start), c.start)):
        if not any(s.start < k.end and k.start < s.end for k in kept):
            kept.append(s)
    return sorted(kept, key=lambda c: c.start)


def detect(text, sensitivity='balanced'):
    """All Vietnamese-rule candidates. Overlaps with model spans are resolved later."""
    return phones(text) + identifiers(text) + names(text, recall=sensitivity == 'recall')
