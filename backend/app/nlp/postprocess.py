"""v3 post-processing steps (plan P4). Each step is pure, config-selected and chosen on validation.

Steps take and return Candidate lists; overlaps are resolved later by span_resolver.
"""
import json
import re
from pathlib import Path

from .entities import Candidate
from .policies import valid_phone

ROOT = Path(__file__).resolve().parents[3]
TITLE = re.compile(r'^(?:Dr|Mr|Mrs|Ms|Miss|Mx|Prof|Professor|Doctor|Nurse|Sir|Madam|Rev|Capt|Officer|Judge)\.?\s+')
NAME_TOKEN = r"[A-Z][a-zA-Z'\-]+"
FIELD_CUE = re.compile(
    r'(?im)^[ \t>*_|-]*(?:\*\*)?(?:full |print |patient |member |employee |client |customer |account holder |'
    r'contact |applicant |student |author |signed |recipient |sender |guest |user |owner )?name(?:\*\*)?'
    r'[ \t]*(?:\*\*)?[:|][ \t]*(?:\*\*)?[ \t]*(' + NAME_TOKEN + r'(?:[ \t]+' + NAME_TOKEN + r'){0,3})')
PHONE_V3 = re.compile(r'(?<![\w+])(?:\+\d{1,3}[ .-]?)?(?:\(\d{1,4}\)[ .-]?)?\d(?:[ .-]?\d){6,14}(?![\w])')
PHONE_CUE_V3 = re.compile(
    r'\b(?:phone(?:\s+(?:number|no\.?))?|telephone|tel\.?|mobile|cell(?:\s+phone)?|fax(?:\s+(?:number|no\.?))?|'
    r'facsimile|contact(?:\s+number)?|call(?:\s+(?:me|us))?|reach(?:\s+(?:me|us))?|whatsapp|sms|text(?:\s+(?:me|us))?)'
    r'(?:\s+(?:at|on|is))*[\s:;,=#*\-|]*$', re.I)
STOP_COMPONENTS = {'Dr', 'Mr', 'Mrs', 'Ms', 'Miss', 'Prof', 'The', 'And', 'Jr', 'Sr', 'II', 'III'}
_DENYLIST = None


def denylist():
    global _DENYLIST
    if _DENYLIST is None:
        path = ROOT / 'configs/v3/person_denylist.json'
        _DENYLIST = set(json.loads(path.read_text(encoding='utf-8'))['tokens']) if path.exists() else set()
    return _DENYLIST


def _overlaps(a, b):
    return a.start < b.end and b.start < a.end


def strip_titles(text, spans):
    out = []
    for s in spans:
        if s.label == 'PERSON':
            m = TITLE.match(text[s.start:s.end])
            if m and s.start + m.end() < s.end:
                s = Candidate(s.start + m.end(), s.end, s.label, s.detectors + ('postprocess:strip-title',))
        out.append(s)
    return out


def trim_punct(text, spans):
    out = []
    for s in spans:
        a, b = s.start, s.end
        while b > a and text[b - 1] in ' \t\r\n.,;:)]}"\'':
            b -= 1
        while a < b and text[a] in ' \t\r\n([{"\'':
            a += 1
        out.append(s if (a, b) == (s.start, s.end) or a >= b else Candidate(a, b, s.label, s.detectors))
    return out


def field_cues(text, spans):
    added = []
    for m in FIELD_CUE.finditer(text):
        a, b = m.span(1)
        c = Candidate(a, b, 'PERSON', ('postprocess:field-cue',))
        if not any(_overlaps(c, s) for s in spans + added):
            added.append(c)
    return spans + added


def propagate_names(text, spans):
    """Re-mark further exact occurrences of detected names and of their name components."""
    names = {text[s.start:s.end] for s in spans if s.label == 'PERSON'}
    strings = set()
    for name in names:
        if re.fullmatch(r"[A-Z][\w'\-]*(?:\s+[A-Z][\w'\-]*)*", name):
            strings.add(name)
            strings.update(p for p in name.split() if len(p) >= 3 and p not in STOP_COMPONENTS)
    added = []
    for value in sorted(strings, key=len, reverse=True):
        for m in re.finditer(r'(?<![\w@.])' + re.escape(value) + r'(?![\w@])', text):
            c = Candidate(m.start(), m.end(), 'PERSON', ('postprocess:propagation',))
            if not any(_overlaps(c, s) for s in spans + added):
                added.append(c)
    return spans + added


def apply_denylist(text, spans):
    blocked = denylist()
    return [s for s in spans if not (s.label == 'PERSON' and s.detectors == ('ner:self-trained',)
                                     and ' ' not in text[s.start:s.end] and text[s.start:s.end] in blocked)]


def phone_rules_v3(text, spans):
    added = []
    for m in PHONE_V3.finditer(text):
        value = m.group()
        if not valid_phone(value):
            continue
        if PHONE_CUE_V3.search(text[max(0, m.start() - 64):m.start()]):
            c = Candidate(m.start(), m.end(), 'PHONE', ('regex:phone-context-v3',))
            if not any(_overlaps(c, s) and s.label != 'PHONE' for s in spans):
                added.append(c)
    return spans + added


def phone_rules_v2(text, spans):
    from .policies import guarded_rules
    added = [c for c in guarded_rules(text) if c.label == 'PHONE']
    return spans + [c for c in added if not any(_overlaps(c, s) and s.label != 'PHONE' for s in spans)]


STEPS = {'phone_rules_v2': phone_rules_v2, 'strip_titles': strip_titles, 'trim_punct': trim_punct, 'field_cues': field_cues,
         'propagate_names': propagate_names, 'denylist': apply_denylist, 'phone_rules_v3': phone_rules_v3}
ORDER = ['denylist', 'strip_titles', 'trim_punct', 'field_cues', 'phone_rules_v2', 'phone_rules_v3', 'propagate_names']


def apply(text, spans, steps):
    unknown = set(steps) - set(STEPS)
    if unknown:
        raise ValueError(f'Unknown post-processing step(s): {sorted(unknown)}')
    for name in ORDER:
        if name in steps:
            spans = STEPS[name](text, list(spans))
    return spans
