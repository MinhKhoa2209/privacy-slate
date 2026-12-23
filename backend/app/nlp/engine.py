"""Serving engine v4, shared by HTTP and offline evaluation.

Layers, all on an NFC copy of the text whose spans are mapped back to the original:
  en  - the self-trained English NER with the validation-selected v3 policy (`prediction_candidates`)
  vi  - Vietnamese rules (rules_vi) and, when present, the self-trained Vietnamese PERSON model
  all - boundary repair for EMAIL/PHONE (e.g. "email:a@b.vn" -> "a@b.vn")
Overlaps are resolved afterwards by span_resolver.
"""
import hashlib
import json
import re
from pathlib import Path

from .detectors import candidates_from_doc
from .entities import Candidate
from .language import VI_LETTERS, segments as language_segments, summary as language_summary
from .normalize import normalize
from .policies import EMAIL, guarded_rules, valid_phone
from . import addresses, postprocess, rules_vi

ROOT = Path(__file__).resolve().parents[3]
CONFIG = json.loads((ROOT/'configs/rules.json').read_text(encoding='utf-8'))
VERSION = CONFIG['version']
PIPELINE = CONFIG.get('pipeline', 'v4')
BASE = CONFIG.get('base', 'ner')
STEPS = list(CONFIG.get('postprocess', []))
SENSITIVITY = ('balanced', 'recall', 'precision')
RECALL_EXTRA = ['phone_rules_v3', 'field_cues', 'propagate_names']
CHUNK = 10_000  # the English model was trained and evaluated on documents up to this size


def _base(text, ner):
    from .policies import combine
    return list(ner) if BASE == 'ner' else combine(text, ner, 'email_guard')


def prediction_candidates(text, ner, mode='hybrid', sensitivity='balanced'):
    """English layer (v3 policy, unchanged). balanced = validation-selected policy; recall adds the
    recall-oriented rules; precision keeps validated NER spans (+ denylist)."""
    if mode == 'ner':
        return list(ner)
    if mode == 'regex':
        return guarded_rules(text)
    if sensitivity not in SENSITIVITY:
        raise ValueError('Unknown sensitivity.')
    if sensitivity == 'recall':
        base = postprocess.apply(text, _base(text, ner), STEPS)
        if BASE == 'ner':
            base = base + [c for c in guarded_rules(text) if c.label == 'EMAIL']
        extra = [step for step in RECALL_EXTRA if step not in STEPS]
        return postprocess.apply(text, base, extra)
    if sensitivity == 'precision':
        guarded = [c for c in ner if (c.label != 'EMAIL' or EMAIL.fullmatch(text[c.start:c.end]))
                   and (c.label != 'PHONE' or valid_phone(text[c.start:c.end]))]
        return postprocess.apply(text, guarded, ['denylist'])
    return postprocess.apply(text, _base(text, ner), STEPS)


def repair_boundaries(text, spans):
    """Cut a field label glued to a value by the English tokenizer ("email:a@b.vn", "SĐT:0912…")."""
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
            rest = value[cut:]
            rest = re.split(r'\s[–—|]\s|\s{2,}|\n', rest)[0]
            stop = next((i for i, c in enumerate(rest) if c.isalpha()), len(rest))  # "0868 990 112 – 89 Võ Thị Sáu"
            rest = rest[:stop].rstrip(' -–—,;:/')
            if not any(c.isdigit() for c in rest):
                continue
            s = Candidate(s.start + cut, s.start + cut + len(rest), s.label, s.detectors)
        out.append(s)
    return out


ROLE_PREFIX = {'ask', 'driver', 'coach', 'customer', 'student', 'patient', 'recruiter', 'courier', 'agent', 'kindly', 'dear', 'hi',
               'hello', 'hey', 'thanks', 'mr', 'mrs', 'ms', 'dr', 'prof', 'sếp', 'team', 'lead', 'teacher', 'uncle', 'auntie',
               'aunt', 'client', 'supplier', 'vendor', 'tour', 'guide', 'shipper', 'pls', 'please', 'cc', 'fyi', 'ping', 'host',
               'speaker', 'mentor', 'intern', 'tenant', 'landlord', 'nominee', 'interviewer', 'stylist', 'chef', 'ceo', 'cto',
               'coo', 'cfo', 'director', 'manager', 'engineer', 'officer', 'captain', 'congrats', 'congratulations', 'welcome',
               'cảm', 'gửi', 'chào', 'kính'}
NOT_PERSON_VALUES = {'CV', 'Kindly', 'Danh', 'Luật', 'Cô', 'Thầy', 'Quý', 'HR', 'QA', 'PR', 'CEO', 'CTO', 'COO', 'CFO', 'PIC',
                     'Sếp', 'Team', 'Admin', 'IT', 'AI', 'Dev', 'Sales', 'Marketing', 'Finance', 'Legal', 'Design', 'Zalo',
                     'Grab', 'Shopee', 'Momo', 'MoMo', 'Lazada', 'Tiki', 'Gmail', 'Slack', 'Jira', 'Figma', 'Google', 'Facebook',
                     'Best', 'Regards', 'Cheers', 'Sincerely', 'Thanks'}


def person_cleanup(text, spans):
    """Cut role words the English model keeps in a name ("Driver Sang", "Ask Tuyet"); drop non-names and places."""
    out = []
    for s in spans:
        if s.label == 'PERSON':
            value = text[s.start:s.end]
            words = value.split()
            start = s.start
            while len(words) > 1 and words[0].lower().rstrip('.,:') in ROLE_PREFIX:
                start = text.index(words[1], start + len(words[0]))
                words.pop(0)
            value = ' '.join(words)
            if text[start:start + len(value)] != value:
                value = text[start:s.end]
            if value in NOT_PERSON_VALUES or value.endswith(' City') or value.lower() in ROLE_PREFIX or \
                    rules_vi._place(value) and not rules_vi._is_name(value.split()):
                continue
            s = Candidate(start, start + len(value), s.label, s.detectors)
        out.append(s)
    return out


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


def _ner(nlp, text, pieces, detector=None):
    out = []
    texts = [text[a:b] for a, b in pieces]
    docs = nlp.pipe(texts) if hasattr(nlp, 'pipe') else map(nlp, texts)
    for (a, _), doc in zip(pieces, docs):
        for c in candidates_from_doc(doc):
            out.append(Candidate(c.start + a, c.end + a, c.label, (detector,) if detector else c.detectors))
    return out


def vi_layer(text, sensitivity, vi_nlp=None, segments=None):
    """Numbers and identifiers everywhere; Vietnamese name rules and model only in vi/mixed paragraphs."""
    segments = segments if segments is not None else language_segments(text)
    vi_parts = [(a, b) for a, b, lang in segments if lang in ('vi', 'mixed')]
    found = rules_vi.identifiers(text)
    for a, b, lang in segments:  # Vietnamese number shapes count as phones only in vi/mixed paragraphs
        found += [Candidate(c.start + a, c.end + a, c.label, c.detectors)
                  for c in rules_vi.phones(text[a:b], prefix_rule=lang != 'en')]
    for a, b, lang in segments:  # Vietnamese names; in English paragraphs only the strict rules (full names, labels)
        found += [Candidate(c.start + a, c.end + a, c.label, c.detectors)
                  for c in rules_vi.names(text[a:b], recall=sensitivity == 'recall', strict=lang == 'en')]
        if lang != 'en':  # the English model misses e-mails inside Vietnamese sentences
            found += [Candidate(c.start + a, c.end + a, c.label, c.detectors)
                      for c in guarded_rules(text[a:b]) if c.label == 'EMAIL']
    found += addresses.detect(text)
    if sensitivity == 'precision':
        found = [c for c in found if c.detectors[0] != 'rule:phone-vn-cue'
                 and not (c.detectors[0] == 'rule:name-vi' and text[c.start:c.end].isascii())]
    if vi_nlp is not None and vi_parts:
        found += [c for c in _ner(vi_nlp, text, vi_parts, 'ner:self-trained-vi') if c.label == 'PERSON']
    return found


def analyze(text, en_nlp=None, vi_nlp=None, sensitivity='balanced'):
    """Candidates in original offsets, plus language info: (candidates, language, segments)."""
    if sensitivity not in SENSITIVITY:
        raise ValueError('Unknown sensitivity.')
    norm = normalize(text)
    t = norm.text
    segs = language_segments(t)
    raw = [] if en_nlp is None else _ner(en_nlp, t, list(_chunks(t)))
    en = prediction_candidates(t, raw, 'hybrid', sensitivity)
    # The English model reads Vietnamese capitalised words as names ("Trụ sở", "Sinh viên"): in Vietnamese
    # paragraphs its PERSON spans are dropped; in mixed ones only names without Vietnamese letters stay.
    lang_at = [(a, b, lang) for a, b, lang in segs]
    def keep(c):
        if c.label != 'PERSON':
            return True
        lang = next((lg for a, b, lg in lang_at if a <= c.start < b), 'en')
        value = t[c.start:c.end]
        if lang != 'en' and rules_vi._blocked(t, c.start, value):  # "chung cư Sky Garden"
            return False
        if lang == 'vi':  # keep foreign names ("Peter Lang") the English model finds inside Vietnamese text
            return rules_vi.looks_foreign(value)
        return lang == 'en' or not any(ch in VI_LETTERS for ch in value.lower())
    found = [c for c in en if keep(c)] + vi_layer(t, sensitivity, vi_nlp, segs)
    found = person_cleanup(t, repair_boundaries(t, found))
    if sensitivity != 'precision':  # list neighbours and repeats of names, inside Vietnamese and mixed paragraphs only
        non_en = [(a, b) for a, b, lang in segs if lang != 'en']
        inside = lambda c: any(a <= c.start and c.end <= b for a, b in non_en)
        found += [c for c in rules_vi.list_names(t, found) if inside(c)]
        found += [c for c in rules_vi.propagate(t, found) if inside(c)]
    mapped = []
    for c in found:
        a, b = norm.to_original(c.start, c.end)
        mapped.append(Candidate(a, b, c.label, c.detectors))
    segments = [(*norm.to_original(a, b), lang) for a, b, lang in segs]
    return mapped, language_summary(t), segments


def detect(text, nlp=None, mode='hybrid', sensitivity='balanced', vi_nlp=None):
    if mode == 'regex':
        return guarded_rules(text)
    return analyze(text, nlp, vi_nlp, sensitivity)[0]


def source_hashes():
    here = Path(__file__).resolve()
    files = [ROOT/'configs/rules.json', ROOT/'configs/v3/person_denylist.json',
             *[here.with_name(n) for n in ['detectors.py', 'policies.py', 'engine.py', 'span_resolver.py', 'postprocess.py',
                                           'rules_vi.py', 'normalize.py', 'language.py', 'addresses.py']]]
    return {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
