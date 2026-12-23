"""Finds text that is not English, so the app can warn that the model will miss things there.

A line counts as non-English only on positive evidence: many words with letters outside plain Latin, or
common function words of another language that outnumber the English ones. Names and codes prove nothing.
"""
import re

ENGLISH = set('''the and of to is in for with please at or you your we our this that are be on from by will can as has have was were
it its not if any all may must been an a their they he she his her them who which when should would do does i my me'''.split())
OTHER = set('''
va cua la co khong duoc cho voi cac nhung nay mot nguoi chi anh ong ba em toi chung vui long lien he dien thoai dia ngay thang gui nhan cam on xin
và của là có không được với các những này một người chị ông bà tôi chúng lòng liên hệ điện thoại địa chỉ ngày tháng gửi nhận cảm ơn số họ tên
el los las una que por para con del se su es en como pero más este esta está son nos usted gracias sobre entre
le les des est une dans pour pas que qui sur avec vous nous votre notre sont ce cette aux du et au mais merci
der die das und ist nicht ein eine mit für auf von zu dem den sich auch wird sind bitte wir sie ihre ich haben oder
il gli di che per non con una sono della delle nel questo alla grazie come anche
o os um uma não com por para dos das ao você seu sua mais foi obrigado
het een van en niet dat zijn voor met op aan wij uw ook naar
'''.split()) - ENGLISH - {'die', 'on', 'a', 'come', 'son', 'long', 'em', 'co', 'la', 'le', 'el', 'de', 'des', 'du', 'van', 'den', 'dos',
                         'das', 'del', 'los', 'las', 'di', 'chi', 'ba', 'o', 'per', 'con', 'en', 'es', 'se', 'su', 'ist', 'os', 'um', 'das'}
WORD = re.compile(r"[^\W\d_]+")
NOISE = re.compile(r'\S+@\S+|https?://\S+|www\.\S+')
MIN_WORDS = 4


def is_non_english(line: str) -> bool:
    words = [w.lower() for w in WORD.findall(NOISE.sub(' ', line))]
    if len(words) < MIN_WORDS:
        return False
    english = sum(w in ENGLISH for w in words)
    accented = sum(not w.isascii() for w in words)
    other = sum(w in OTHER for w in words)
    if accented >= 3 and accented / len(words) >= 0.3 and accented > english:
        return True
    return other >= 2 and other / len(words) >= 0.15 and other > english


def non_english_share(text: str) -> float:
    """Share of the letters that sit in non-English lines."""
    total = foreign = 0
    for line in text.splitlines():
        letters = sum(c.isalpha() for c in line)
        total += letters
        if letters and is_non_english(line):
            foreign += letters
    return foreign / total if total else 0.0
