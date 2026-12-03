import re
from .entities import Candidate

EMAIL = re.compile(r'(?<![\w.+-])[A-Za-z0-9.!#$%&\'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+(?![\w-])')
PHONE = re.compile(r'(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)|\d{2,4})(?:[ .-]?\d){5,12}(?!\w)')
DATE = re.compile(r'^\d{2,4}[-/.]\d{1,2}[-/.]\d{2,4}$')
PHONE_CONTEXT = re.compile(
    r'\b(?:call|phone|tel|mobile|contact|fax|text|reach)'
    r'(?:\s+(?:me|us|at|on|number|is))*\s*[:=]?\s*$', re.I)
VERSION = 'privacy-slate-rules-v1'


def detect_rules(text: str) -> list[Candidate]:
    candidates = [Candidate(m.start(), m.end(), 'EMAIL', ('regex:email-v1',))
                  for m in EMAIL.finditer(text)]
    for match in PHONE.finditer(text):
        value = match.group()
        digits = sum(c.isdigit() for c in value)
        context = text[max(0, match.start()-32):match.start()]
        structured = value.startswith('+') or '(' in value or '-' in value or '.' in value
        if 8 <= digits <= 15 and not DATE.fullmatch(value) and (structured or PHONE_CONTEXT.search(context)):
            candidates.append(Candidate(match.start(), match.end(), 'PHONE', ('regex:phone-v1',)))
    return candidates


def detect_ner(text: str, nlp) -> list[Candidate]:
    return candidates_from_doc(nlp(text))


def candidates_from_doc(doc) -> list[Candidate]:
    return [Candidate(e.start_char, e.end_char, e.label_, ('ner:self-trained',))
            for e in doc.ents if e.label_ in {'PERSON', 'EMAIL', 'PHONE'}]
