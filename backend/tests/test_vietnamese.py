import pytest

from backend.app.nlp import engine, language, rules_vi
from backend.app.nlp.entities import Candidate
from backend.app.nlp.normalize import normalize
from backend.app.nlp.pseudonymizer import annotate, render
from backend.app.nlp.span_resolver import resolve


def found(text, sensitivity='balanced'):
    spans, _ = resolve(text, engine.analyze(text, None, None, sensitivity)[0])
    return [(s.label, text[s.start:s.end]) for s in spans]


def test_vietnamese_names_phones_and_labelled_identifiers():
    text = ('Họ tên: Phạm Thu Hà\nCCCD: 079203001234\nSĐT: 0912 345 678\nSTK: 0071000123456 Vietcombank\n'
            'MST: 0312345678\nHộ chiếu: C1234567\nNgười giới thiệu là ông Nguyễn Văn An.')
    assert found(text) == [('PERSON', 'Phạm Thu Hà'), ('NATIONAL_ID', '079203001234'), ('PHONE', '0912 345 678'),
                           ('BANK_ACCOUNT', '0071000123456'), ('TAX_ID', '0312345678'), ('PASSPORT', 'C1234567'),
                           ('PERSON', 'Nguyễn Văn An')]


def test_numbers_without_evidence_are_not_reported():
    text = 'Số 079203001234 nằm trong mã đơn 0912345678; mã hóa đơn 0071000123456.'
    assert found(text) == []


def test_places_streets_and_schools_are_not_names():
    text = 'Văn phòng ở đường Lê Lợi, Hà Nội, gần trường THPT Trần Phú và bệnh viện Bạch Mai.'
    assert [label for label, _ in found(text)] == []


def test_names_without_diacritics_need_a_distinctive_surname():
    assert found('Lien he Nguyen Van An qua so 0912345678') == [('PERSON', 'Nguyen Van An'), ('PHONE', '0912345678')]
    assert found('Le Monde and Do Androids appear here.') == []


def test_given_names_after_titles_and_recall_repeats_them():
    text = 'Gặp anh Nam ở quán. Nam nói sẽ đến muộn.'
    assert found(text) == [('PERSON', 'Nam')]
    assert found(text, 'recall') == [('PERSON', 'Nam'), ('PERSON', 'Nam')]


def test_international_and_landline_vietnamese_phones():
    text = 'Gọi +84 912 345 678 hoặc (028) 3822 1234 hoặc 84-912-345-679.'
    labels = found(text)
    assert ('PHONE', '+84 912 345 678') in labels and ('PHONE', '84-912-345-679') in labels


def test_nfd_text_keeps_original_offsets():
    text = 'Liên hệ Nguye\u0302\u0303n Văn Bình 😀 qua 0912 345 678.'
    spans = found(text)
    assert spans[0] == ('PERSON', 'Nguye\u0302\u0303n Văn Bình')
    norm = normalize(text)
    assert norm.text != text and len(norm.text) == len(text) - 2


def test_boundary_repair_cuts_glued_field_labels():
    text = 'email:ngoc@gm.vn SĐT:0912.345.678'
    ner = [Candidate(0, 16, 'EMAIL', ('ner:self-trained',)), Candidate(17, 33, 'PHONE', ('ner:self-trained',))]
    repaired = engine.repair_boundaries(text, ner)
    assert [text[c.start:c.end] for c in repaired] == ['ngoc@gm.vn', '0912.345.678']


@pytest.mark.parametrize('text,expected', [
    ('Chào anh Nguyễn Văn An, vui lòng liên hệ chị Ngọc.', 'vi'),
    ('Please contact Alice at alice@example.com.', 'en'),
    ('Hi team, khách hàng Lê Minh Khoa muốn đổi lịch. Please email me.', 'mixed'),
    ('Chao anh Nguyen Van An, vui long lien he chi Ngoc qua so dien thoai', 'vi')])
def test_language_detection(text, expected):
    assert language.detect(text) == expected


def test_new_labels_mask_and_partial_keep_only_three_characters():
    text = 'CCCD 079203001234, STK 0071000123456'
    spans = [Candidate(5, 17, 'NATIONAL_ID', ()), Candidate(23, 36, 'BANK_ACCOUNT', ())]
    ids = [e['id'] for e in annotate(text, spans)]
    assert render(text, spans, ids)['masked_text'] == 'CCCD [NATIONAL_ID_1], STK [BANK_ACCOUNT_1]'
    assert render(text, spans, ids, 'partial')['masked_text'] == 'CCCD *********234, STK **********456'
    assert render(text, spans, ids, 'surrogate')['masked_text'] == 'CCCD 000000000001, STK 0000000001'


def test_vietnamese_surrogates_look_vietnamese_and_use_unassigned_prefix():
    text = 'Anh Nguyễn Văn An, 0912 345 678'
    spans = [Candidate(4, 17, 'PERSON', ()), Candidate(19, 31, 'PHONE', ())]
    ids = [e['id'] for e in annotate(text, spans)]
    assert render(text, spans, ids, 'surrogate')['masked_text'] == 'Anh Nguyễn Văn A, 0100 000 001'


def test_rules_vi_detect_is_pure():
    text = 'CCCD: 001099012345'
    assert rules_vi.detect(text) == rules_vi.detect(text)


def test_addresses_with_units_streets_and_admin_areas():
    text = ('Địa chỉ: số 12 ngõ 34 phố Kim Mã, Ba Đình, Hà Nội.\n'
            'Giao tới tầng 3, 45 Lê Duẩn, phường Bến Nghé, quận 1 nhé.\n'
            'Hẹn ngày 15 tháng 3, phòng họp số 2.')
    assert [x for x in found(text) if x[0] == 'ADDRESS'] == [
        ('ADDRESS', 'số 12 ngõ 34 phố Kim Mã, Ba Đình, Hà Nội'),
        ('ADDRESS', 'tầng 3, 45 Lê Duẩn, phường Bến Nghé, quận 1')]


def test_english_dates_and_legal_phrases_are_not_addresses():
    text = 'Signed on 15 Oct 2024, by and between the parties, effective 09/15/2026 at noon.'
    assert [x for x in found(text) if x[0] == 'ADDRESS'] == []


def test_mixed_greetings_and_foreign_names_in_vietnamese_text():
    text = 'Hi Quân, nhờ anh gửi file trước 5h. Cảm ơn Thảo nhé! @Khoa xem giúp.'
    assert [v for label, v in found(text) if label == 'PERSON'] == ['Quân', 'Thảo', 'Khoa']  # rules only, no English model


def test_ascii_surname_lookalikes_are_not_names():
    text = 'She moved to La Romana last year and later to La Fayette.'
    assert [x for x in found(text) if x[0] == 'PERSON'] == []


def test_address_masking_styles():
    text = 'Địa chỉ: 45 Lê Duẩn, phường Bến Nghé, quận 1'
    spans = [Candidate(9, len(text), 'ADDRESS', ('rule:address-vi',))]
    ids = [e['id'] for e in annotate(text, spans)]
    assert render(text, spans, ids)['masked_text'] == 'Địa chỉ: [ADDRESS_1]'
    assert render(text, spans, ids, 'partial')['masked_text'] == 'Địa chỉ: ***, quận 1'


def test_names_after_titles_and_roles_without_surname():
    text = 'Chị Ngọc Lan nhờ em gửi file. Shipper Trịnh Văn Hòa đã giao hàng. Tổng đài viên Mai Hương xin nghe.'
    assert [v for label, v in found(text) if label == 'PERSON'] == ['Ngọc Lan', 'Trịnh Văn Hòa', 'Mai Hương']


def test_given_names_in_a_row_but_not_places():
    text = 'Hôm qua Thanh Tâm ghé văn phòng. Chi nhánh Bình Dương và Long An đều đạt chỉ tiêu.'
    assert [v for label, v in found(text) if label == 'PERSON'] == ['Thanh Tâm']


def test_list_neighbours_and_repeats_of_a_known_name():
    text = 'Ca trực gồm Quyên, Dũng và Hiếu. Nhắc Quyên mang chìa khóa.'
    assert [v for label, v in found(text) if label == 'PERSON'] == ['Quyên', 'Dũng', 'Hiếu', 'Quyên']


def test_lower_case_vocative_and_hotline():
    text = 'chị thắm ơi, tổng đài 1900 1234 báo lỗi rồi'
    assert found(text) == [('PERSON', 'thắm'), ('PHONE', '1900 1234')]


def test_wifi_password_is_not_a_phone_and_account_cue_is_a_bank_account():
    text = 'Mật khẩu wifi: 0912000111. Chuyển vào tài khoản 0601000123456 tại BIDV.'
    assert found(text) == [('BANK_ACCOUNT', '0601000123456')]


def test_address_with_building_name_and_trailing_words_trimmed():
    text = 'Hẹn ở Saigon Hub, 12 Pasteur, Bến Nghé, Quận 1 lúc 3h nhé.'
    assert [x for x in found(text) if x[0] == 'ADDRESS'] == [('ADDRESS', 'Saigon Hub, 12 Pasteur, Bến Nghé, Quận 1')]


def test_id_card_layout_from_ocr():
    text = ('CĂN CƯỚC CÔNG DÂN\nSố / No.: 001095012345\nHọ và tên / Full name:\nNGUYEN VÂN THỬ\n'
            'Giới tính / Sex: Nam Quốc tịch: Việt Nam\nNơi thường trú / Place of residence:\nSố 5 ngõ 7 Kim Mã, Ba Đình, Hà Nội')
    assert found(text) == [('NATIONAL_ID', '001095012345'), ('PERSON', 'NGUYEN VÂN THỬ'),
                           ('ADDRESS', 'Số 5 ngõ 7 Kim Mã, Ba Đình, Hà Nội')]
