"""Paragraph-level language routing: 'vi', 'en' or 'mixed'. A heuristic, not a classifier.

Vietnamese is recognised by letters outside basic Latin used in Vietnamese and by common
function words, so text written without diacritics is still caught when it has enough of them.
"""
import re

VI_LETTERS = set('ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ')
VI_WORDS = {
    'và', 'của', 'là', 'có', 'không', 'được', 'cho', 'với', 'các', 'những', 'này', 'một', 'người', 'khách', 'hàng',
    'chị', 'anh', 'ông', 'bà', 'em', 'tôi', 'chúng', 'vui', 'lòng', 'liên', 'hệ', 'số', 'điện', 'thoại', 'địa', 'chỉ',
    # common words written without diacritics
    'va', 'cua', 'la', 'khong', 'duoc', 'voi', 'cac', 'nhung', 'nay', 'mot', 'nguoi', 'chi', 'ong', 'toi', 'chung',
    'vui', 'long', 'lien', 'he', 'so', 'dien', 'thoai', 'dia', 'ngay', 'thang', 'nam', 'ban', 'gui', 'nhan',
}
EN_WORDS = {
    'the', 'and', 'of', 'to', 'is', 'in', 'for', 'with', 'please', 'contact', 'at', 'or', 'you', 'your', 'we', 'our',
    'this', 'that', 'are', 'be', 'on', 'from', 'by', 'will', 'can', 'call', 'email', 'phone', 'thanks', 'regards', 'dear',
}
WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
NOISE = re.compile(r"\S+@\S+|https?://\S+|www\.\S+")  # e-mail addresses and links say nothing about the language


def _words(text):
    return WORD.findall(NOISE.sub(" ", text))


def detect(text: str) -> str:
    words = [w.lower() for w in _words(text)]
    if not words:
        return 'en'
    letters = sum(len(w) for w in words)
    vi_letters = sum(1 for w in words for c in w if c in VI_LETTERS)
    vi_hits = sum(w in VI_WORDS for w in words)
    en_hits = sum(w in EN_WORDS for w in words)
    vi_score = vi_letters / max(letters, 1) * 10 + vi_hits / len(words) * 3
    en_score = en_hits / len(words) * 3
    vi = vi_score >= 0.35 or (vi_hits >= 3 and vi_hits > en_hits)
    en = en_hits >= 2 and en_score >= 0.25
    if vi and en:
        return 'mixed'
    return 'vi' if vi else 'en'


def segments(text: str) -> list[tuple[int, int, str]]:
    """Paragraphs (split on blank lines or single line breaks) with their language."""
    out, start = [], 0
    for m in re.finditer(r'\n', text):
        if m.start() > start:
            out.append((start, m.start()))
        start = m.end()
    if start < len(text):
        out.append((start, len(text)))
    parts = [(a, b, detect(text[a:b]), len(_words(text[a:b]))) for a, b in out if text[a:b].strip()]
    # Short lines ("Email: a@b.vn", "Thanks,") say little: they take the language of the nearest long line.
    long = [p for p in parts if p[3] >= 4]
    result = []
    for a, b, lang, words in parts:
        if words < 4 and long:
            lang = min(long, key=lambda p: min(abs(p[0] - b), abs(a - p[1])))[2]
        result.append((a, b, lang))
    return result


def summary(text: str) -> str:
    """'vi', 'en', 'mixed' for the whole text (by characters per language)."""
    totals = {'vi': 0, 'en': 0, 'mixed': 0}
    for a, b, lang in segments(text):
        totals[lang] += b - a
    used = [k for k, v in totals.items() if v]
    if not used:
        return 'en'
    if totals['mixed'] or (totals['vi'] and totals['en']):
        return 'mixed'
    return used[0]
