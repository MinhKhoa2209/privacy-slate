"""Serving engine v5 (English), shared by HTTP and offline evaluation.

  1. NFC copy of the text; every span is mapped back to the original offsets.
  2. Self-trained NER, on pieces of at most CHUNK characters.
  3. Dates right after "date of birth" or "born on"; boundary repair ("email:a@b.com" -> "a@b.com");
     removal of sign-off words read as names.
  4. "recall" (Catch more in the app) adds context rules the model can miss.
Overlaps are resolved afterwards by span_resolver.
"""
import hashlib
import json
import re
from pathlib import Path

from .detectors import candidates_from_doc
from .entities import Candidate
from .language import non_english_share
from .normalize import normalize
from .policies import guarded_rules
from . import postprocess
from .postprocess import overlaps_any

ROOT = Path(__file__).resolve().parents[3]
CONFIG = json.loads((ROOT/'configs/rules.json').read_text(encoding='utf-8'))
VERSION = CONFIG['version']
SERVED = tuple(CONFIG['supported_types'])
SENSITIVITY = ('balanced', 'recall')
RECALL_STEPS = ['typed_numbers', 'phone_rules_v3', 'propagate_names']
CHUNK = 10_000  # the model was trained and evaluated on documents up to this size
NON_ENGLISH_WARNING_SHARE = 0.1
NOT_NAMES = {'Best', 'Regards', 'Cheers', 'Sincerely', 'Thanks', 'Team', 'HR', 'Admin', 'CEO', 'CTO', 'CFO', 'COO'}


def add_recall_rules(text, spans):
    """Rules that find more at the cost of more false alarms: e-mails, cued numbers and dates, repeated names."""
    spans = spans + [c for c in guarded_rules(text) if c.label == 'EMAIL' and not overlaps_any(c, spans)]
    return [c for c in postprocess.apply(text, spans, RECALL_STEPS) if c.label in SERVED]


def repair_boundaries(text, spans):
    """Cut a field label glued to a value by the tokenizer ("email:a@b.com", "Phone:555…")."""
    out = []
    for s in spans:
        value = text[s.start:s.end]
        if s.label == 'EMAIL' and ':' in value.split('@')[0]:
            cut = value.rindex(':', 0, value.index('@')) + 1 if '@' in value else 0
            s = Candidate(s.start + cut, s.end, s.label, s.detectors)
        elif s.label == 'PHONE':
            cut = next((i for i, c in enumerate(value) if c.isdigit() or c in '+('), None)
            if cut is None:
                continue
            rest = re.split(r'\s[–—|]\s|\s{2,}|\n', value[cut:])[0]
            stop = next((i for i, c in enumerate(rest) if c.isalpha()), len(rest))
            rest = rest[:stop].rstrip(' -–—,;:/')
            if not any(c.isdigit() for c in rest):
                continue
            s = Candidate(s.start + cut, s.start + cut + len(rest), s.label, s.detectors)
        out.append(s)
    return out


def drop_sign_offs(text, spans):
    return [s for s in spans if s.label != 'PERSON' or text[s.start:s.end].strip(' ,.') not in NOT_NAMES]


def _chunks(text):
    """Pieces of at most CHUNK code points, cut at line breaks where possible."""
    start = 0
    while start < len(text):
        end = min(len(text), start + CHUNK)
        if end < len(text):
            cut = text.rfind('\n', start, end)
            end = cut + 1 if cut > start else end
        yield start, end
        start = end


def _ner(nlp, text):
    pieces = list(_chunks(text))
    texts = [text[a:b] for a, b in pieces]
    docs = nlp.pipe(texts) if hasattr(nlp, 'pipe') else map(nlp, texts)
    return [Candidate(c.start + a, c.end + a, c.label, c.detectors)
            for (a, _), doc in zip(pieces, docs) for c in candidates_from_doc(doc, SERVED)]


def analyze(text, nlp, sensitivity='balanced'):
    """Candidates in original offsets, before overlap resolution."""
    if sensitivity not in SENSITIVITY:
        raise ValueError('Unknown sensitivity.')
    norm = normalize(text)
    spans = _ner(nlp, norm.text)
    if 'DATE_OF_BIRTH' in SERVED:
        spans = postprocess.birth_dates(norm.text, spans)
    if sensitivity == 'recall':
        spans = add_recall_rules(norm.text, spans)
    spans = drop_sign_offs(norm.text, repair_boundaries(norm.text, spans))
    return [Candidate(*norm.to_original(c.start, c.end), c.label, c.detectors) for c in spans]


def regex_only(text):
    """Diagnostic mode without the model: e-mails and cued phone numbers."""
    return guarded_rules(text)


def language_warnings(text):
    """The model reads English only; a silent miss on other languages would look like a safe document."""
    return ['NON_ENGLISH_TEXT'] if non_english_share(normalize(text).text) >= NON_ENGLISH_WARNING_SHARE else []


def source_hashes():
    here = Path(__file__).resolve()
    files = [ROOT/'configs/rules.json',
             *[here.with_name(n) for n in ['detectors.py', 'entities.py', 'policies.py', 'engine.py', 'span_resolver.py',
                                           'postprocess.py', 'normalize.py', 'language.py']]]
    return {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
