"""Synthetic Vietnamese training data for the PERSON model (ner-vi). Deterministic given --seed.

  python backend/scripts/vi/generate_training.py --documents 20000 --seed 7

Names are built from lists of common surnames, middle and given names written for this project
(common words, no external dataset). Templates mix forms, chats, emails, notices and contracts,
with decoys: streets, schools, companies and places named after people, which are NOT labelled.
Version 2 adds names followed by punctuation and given names without titles.
Output: data/vi/train.jsonl, data/vi/dev.jsonl and data/vi/manifest.json (git-ignored, rebuilt by the script).
"""
from _bootstrap import ROOT
import argparse
import hashlib
import json
import random
import unicodedata

SURNAMES = [('Nguyễn', 38), ('Trần', 11), ('Lê', 9), ('Phạm', 7), ('Hoàng', 4), ('Huỳnh', 3), ('Phan', 4), ('Vũ', 3),
            ('Võ', 3), ('Đặng', 2), ('Bùi', 2), ('Đỗ', 2), ('Hồ', 1.5), ('Ngô', 1.5), ('Dương', 1), ('Lý', 1),
            ('Đào', 0.6), ('Đoàn', 0.6), ('Trịnh', 0.6), ('Đinh', 0.6), ('Lâm', 0.5), ('Mai', 0.5), ('Trương', 0.6),
            ('Lương', 0.4), ('Tạ', 0.3), ('Cao', 0.4), ('Hà', 0.4), ('Lưu', 0.3), ('Quách', 0.2), ('Châu', 0.2),
            ('Kiều', 0.2), ('Thái', 0.2), ('Tô', 0.2), ('Phùng', 0.2), ('Vương', 0.2), ('Triệu', 0.1), ('Âu', 0.1)]
MIDDLE_M = ['Văn', 'Minh', 'Đức', 'Quang', 'Hữu', 'Thanh', 'Quốc', 'Hoàng', 'Gia', 'Tuấn', 'Công', 'Xuân', 'Ngọc', 'Bảo', 'Thành', 'Nhật', 'Đình', 'Trọng']
MIDDLE_F = ['Thị', 'Ngọc', 'Thu', 'Thanh', 'Kim', 'Mỹ', 'Bích', 'Hồng', 'Thùy', 'Phương', 'Khánh', 'Diệu', 'Minh', 'Lan', 'Hải', 'Bảo', 'Tuyết']
GIVEN_M = ['An', 'Bình', 'Cường', 'Dũng', 'Đạt', 'Hùng', 'Huy', 'Hưng', 'Khoa', 'Khánh', 'Long', 'Minh', 'Nam', 'Phong', 'Phúc',
           'Quân', 'Sơn', 'Tài', 'Thắng', 'Thịnh', 'Toàn', 'Trung', 'Tuấn', 'Việt', 'Vinh', 'Bảo', 'Đức', 'Hiếu', 'Kiên',
           'Lâm', 'Lộc', 'Nghĩa', 'Nhân', 'Quang', 'Thành', 'Tín', 'Trí', 'Tùng', 'Hải', 'Hoà', 'Khang', 'Duy', 'Tâm']
GIVEN_F = ['Anh', 'Chi', 'Dung', 'Duyên', 'Giang', 'Hà', 'Hạnh', 'Hằng', 'Hiền', 'Hoa', 'Hương', 'Huyền', 'Lan', 'Linh',
           'Loan', 'Mai', 'My', 'Nga', 'Ngân', 'Ngọc', 'Nhung', 'Oanh', 'Phương', 'Quyên', 'Thảo', 'Thư', 'Trang', 'Trâm',
           'Tuyết', 'Uyên', 'Vân', 'Vy', 'Xuân', 'Yến', 'Diệp', 'Châu', 'Hân', 'Nhi', 'Tiên', 'Thủy', 'Liên', 'Ánh']
FOREIGN = ['Sarah Johnson', 'David Lee', 'Emily Tran', 'Michael Brown', 'Anna Müller', 'Kevin Nguyen', 'John Smith', 'Lisa Wong',
           'Tom Harris', 'Jessica Park', 'Robert Chen', 'Mark Wilson', 'Laura Kim', 'Peter Novak', 'Yuki Tanaka']
STREET_PEOPLE = ['Lê Lợi', 'Trần Hưng Đạo', 'Nguyễn Trãi', 'Lý Thường Kiệt', 'Hai Bà Trưng', 'Nguyễn Huệ', 'Lê Duẩn',
                 'Phạm Văn Đồng', 'Võ Văn Kiệt', 'Nguyễn Văn Linh', 'Trần Phú', 'Lê Quý Đôn', 'Chu Văn An', 'Nguyễn Du',
                 'Phan Đình Phùng', 'Lê Văn Sỹ', 'Nguyễn Thị Minh Khai', 'Điện Biên Phủ', 'Pasteur', 'Hoàng Diệu']
PLACES = ['Hà Nội', 'Đà Nẵng', 'Huế', 'Cần Thơ', 'Hải Phòng', 'Nha Trang', 'Đà Lạt', 'Vũng Tàu', 'Quận 1', 'Thủ Đức',
          'Bình Dương', 'Đồng Nai', 'Hà Giang', 'Cao Bằng', 'Phú Quốc', 'Sài Gòn', 'Hội An', 'Biên Hòa']
COMPANIES = ['Công ty TNHH Minh Phát', 'Công ty Cổ phần Thành Công', 'Tập đoàn Hòa Phát', 'Ngân hàng Vietcombank',
             'Công ty Nguyễn Kim', 'Công ty TNHH Thái Bình Dương', 'Công ty Phúc Long', 'Trung tâm Anh ngữ Việt Mỹ']

PERSONAL = [  # {N} full name, {G} given name with title before, {F} foreign name
    'Chào anh {N}, em gửi lại hồ sơ như đã trao đổi.', 'Kính gửi ông {N}, công ty xin thông báo lịch họp.',
    'Kính gửi bà {N}, chúng tôi đã nhận được đơn của bà.', 'Họ và tên: {N}', 'Họ tên: {N}', 'Người liên hệ: {N}',
    'Người nhận: {N}', 'Chủ tài khoản: {N}', 'Tên khách hàng: {N}', 'Người đại diện: ông {N}', 'Bên mua: bà {N}',
    '{N} đã hoàn thành khóa đào tạo.', 'Cảm ơn {N} đã tham gia khảo sát.', 'Bệnh nhân {N} nhập viện lúc 8 giờ.',
    'Học sinh {N} lớp 10A2 được khen thưởng.', 'Sinh viên {N} nộp bài đúng hạn.', 'Giám đốc {N} phát biểu khai mạc.',
    'Tôi là {N}, hiện công tác tại phòng kinh doanh.', 'Mình tên {N}, rất vui được làm quen.',
    'anh {G} ơi, mai họp lúc mấy giờ ạ?', 'chị {G} gửi giúp em bảng lương nhé.', 'Gặp anh {G} ở sảnh lúc 9 giờ.',
    'Nhờ chị {G} ký giúp biên bản.', 'Cô {G} chủ nhiệm lớp 5A nhắc phụ huynh nộp học phí.', 'Liên hệ {G} để được hỗ trợ.',
    'Em là {G}, em gọi từ bộ phận chăm sóc khách hàng.', 'Bác {G} ở cuối hẻm nhờ trông nhà giúp.',
    'Chuyển giúp mình cho {G2} nhé.', 'Tổng đài viên {G2} xin nghe.', 'Hôm qua {G2} nhắn là sẽ đến muộn.',
    'Mời {N} lên nhận giải.', 'Danh sách: {N}, {N}, {N}.', '{N} và {N} là đồng nghiệp ở cùng phòng.',
    'Thư mời phỏng vấn gửi ứng viên {N}.', 'Ca trực: điều dưỡng {N}.', 'Đề nghị anh {N} bổ sung giấy tờ.',
    'Recruiter {F} sẽ liên hệ bạn {G2} trong tuần này.', 'Cảm ơn {F} đã chia sẻ tại hội thảo.',
    'Hi {F}, chị {G} gửi báo cáo rồi nhé.', 'Meeting với {F} và anh {N} vào thứ Ba.',
    'Ông bà {N} – {N} trân trọng báo tin vui.', 'Thầy {N} dạy Toán lớp 11.', 'Tác giả {N} ra mắt sách mới.',
    # v2: names followed by punctuation and particles, given names without a title
    'Gọi cho anh {G} theo số trong danh bạ.', 'Mình chuyển cho {G2} rồi nhé.', 'Liên hệ tổng đài viên {G2} để được hỗ trợ.',
    'Phụ huynh là chị {G} (mẹ của bé).', 'Người nhận: {N} – kế toán.', 'Nhờ {G2} gửi lại file, cảm ơn.', 'Hỏi {G2} xem đã xong chưa.',
    'Cảm ơn {G2}!', 'Hi {G2}, mai họp lúc 9h nhé.', 'Báo cáo do {G2} chuẩn bị.', '{G2} ơi, xuống sảnh nhận hàng.',
    'Ca chiều có {G2} và {G2}.', 'Thanks {F} for the update.', 'Gặp {F} ở sảnh lúc 10h.',
]
DECOYS = [
    'Văn phòng nằm trên đường {S}, {P}.', 'Trường THPT {S} tổ chức lễ khai giảng.', 'Xe buýt số 3 chạy qua {S}.',
    'Hội nghị diễn ra tại {P}.', '{C} tuyển dụng nhân viên bán hàng.', 'Đường {S} cấm xe từ 22 giờ.',
    'Chi nhánh {C} tại {P} mở cửa từ 8 giờ.', 'Thời tiết {P} hôm nay có mưa.', 'Ga {P} bán vé tàu Tết.',
    'Sinh viên liên hệ văn phòng khoa để nhận bằng.', 'Trụ sở chính đặt tại {P}.', 'Tên công ty: {C}.',
    'Mã số thuế của {C} đã được cập nhật.', 'Giao hàng tới số 12 {S}, {P}.', 'Công viên {S} mở cửa từ 5 giờ sáng.',
    'Phường Bến Nghé, quận 1 sẽ cắt điện ngày mai.', 'Hôm nay trời đẹp, mọi người đi dã ngoại nhé.',
    'Mã đơn hàng KH-2026-0142 đã được giao.', 'Xin vui lòng giữ trật tự trong phòng họp.',
    # v2: capitalised words that are not names
    'Sinh viên năm cuối nộp đồ án trước 30/6.', 'Tên công ty: {C}.', 'Rẽ phải vào {S} là tới.', 'Đi thẳng đường {S} rồi quẹo trái.',
    'Hội nghị Khách hàng thường niên tổ chức tại {P}.', 'Phòng Kế toán chuyển lên tầng 5.', 'Ban Giám đốc họp lúc 8h.',
    'Trung tâm Thương mại {P} mở cửa đến 22h.', 'Kỳ thi Trung học phổ thông Quốc gia sắp diễn ra.',
]


def pick_weighted(rng, items):
    total = sum(w for _, w in items)
    x = rng.random() * total
    for v, w in items:
        x -= w
        if x <= 0:
            return v
    return items[-1][0]


def full_name(rng):
    female = rng.random() < 0.5
    parts = [pick_weighted(rng, SURNAMES), rng.choice(MIDDLE_F if female else MIDDLE_M)]
    if rng.random() < 0.3:
        parts.append(rng.choice(MIDDLE_F if female else MIDDLE_M))
    parts.append(rng.choice(GIVEN_F if female else GIVEN_M))
    if rng.random() < 0.12:
        parts = [parts[0], parts[-1]]
    return ' '.join(dict.fromkeys(parts)) if len(set(parts)) < len(parts) else ' '.join(parts)


def given(rng, two=False):
    female = rng.random() < 0.5
    g = rng.choice(GIVEN_F if female else GIVEN_M)
    return f'{rng.choice(MIDDLE_F if female else MIDDLE_M)} {g}' if two else g


def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text) if not unicodedata.combining(c)).replace('đ', 'd').replace('Đ', 'D')


def sentence(rng, template):
    out, ents, i = [], [], 0
    while i < len(template):
        j = template.find('{', i)
        if j < 0:
            out.append(template[i:])
            break
        out.append(template[i:j])
        k = template.index('}', j)
        slot = template[j + 1:k]
        value = {'N': lambda: full_name(rng), 'G': lambda: given(rng), 'G2': lambda: given(rng, True),
                 'F': lambda: rng.choice(FOREIGN), 'S': lambda: rng.choice(STREET_PEOPLE),
                 'P': lambda: rng.choice(PLACES), 'C': lambda: rng.choice(COMPANIES)}[slot]()
        start = sum(len(x) for x in out)
        if slot in ('N', 'G', 'G2', 'F'):
            if slot == 'N' and rng.random() < 0.06 and template.split('{')[0].rstrip().endswith(':'):
                value = value.upper()
            ents.append((start, start + len(value)))
        out.append(value)
        i = k + 1
    return ''.join(out), ents


def document(rng):
    parts, ents, length = [], [], 0
    for _ in range(rng.randint(1, 4)):
        template = rng.choice(PERSONAL if rng.random() < 0.7 else DECOYS)
        text, spans = sentence(rng, template)
        sep = '' if not parts else ('\n' if rng.random() < 0.4 else ' ')
        length += len(sep)
        ents += [(a + length, b + length) for a, b in spans]
        parts += [sep, text]
        length += len(text)
    text = ''.join(parts)
    if rng.random() < 0.12:  # written without diacritics
        text = fold(text)
    if rng.random() < 0.08:  # chat style: all lower case, so names are hard
        text = text.lower()
    return {'text': text, 'entities': [{'start': a, 'end': b, 'label': 'PERSON'} for a, b in ents]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--documents', type=int, default=20000)
    ap.add_argument('--seed', type=int, default=7)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    docs = [document(rng) for _ in range(args.documents)]
    out = ROOT / 'data/vi'
    out.mkdir(parents=True, exist_ok=True)
    cut = int(len(docs) * 0.9)
    files = {}
    for name, part in (('train', docs[:cut]), ('dev', docs[cut:])):
        body = ''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in part)
        (out / f'{name}.jsonl').write_text(body, encoding='utf-8', newline='\n')
        files[name] = {'documents': len(part), 'sha256': hashlib.sha256(body.encode()).hexdigest()}
    script = (ROOT / 'backend/scripts/vi/generate_training.py').read_bytes()
    manifest = {'generator_sha256': hashlib.sha256(script).hexdigest(), 'seed': args.seed, 'files': files,
                'label': 'PERSON', 'note': 'synthetic; disjoint by construction from the hand-written eval sets in data/eval'}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(manifest)


if __name__ == '__main__':
    main()
