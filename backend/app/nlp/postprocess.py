"""Context rules for the recall mode ("Catch more"). Each step is pure: it takes and returns Candidate lists.
Overlaps are resolved later by span_resolver.
"""
import re

from .entities import Candidate
from .policies import valid_phone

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


def _overlaps(a, b):
    return a.start < b.end and b.start < a.end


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


STEPS = {'field_cues': field_cues, 'phone_rules_v3': phone_rules_v3, 'propagate_names': propagate_names}


def apply(text, spans, steps):
    for name in STEPS:  # fixed order: repeated names are searched last
        if name in steps:
            spans = STEPS[name](text, list(spans))
    return spans
