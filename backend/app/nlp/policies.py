"""Development policies; selection uses validation, never an evaluated test set."""
import ipaddress
import re
from .detectors import EMAIL, PHONE, DATE, detect_rules
from .entities import Candidate

POLICIES = ('legacy', 'ner_only', 'email_guard', 'phone_context', 'phone_context_strict')
PHONE_CUE = re.compile(
    r'\b(?:phone(?:\s+(?:number|no\.?))?|telephone|tel\.?|mobile|cell(?:\s+phone)?|'
    r'contact(?:\s+number)?|call(?:\s+(?:me|us))?|reach(?:\s+(?:me|us))?)'
    r'(?:\s+(?:at|on|is))*[\s:;,=#*\-]*$', re.I)
SSN = re.compile(r'^\d{3}-\d{2}-\d{4}$')


def valid_phone(value):
    if not 8 <= sum(c.isdigit() for c in value) <= 15 or DATE.fullmatch(value) or SSN.fullmatch(value):
        return False
    if not re.fullmatch(r'[+\d\s().-]+', value):
        return False
    try:
        ipaddress.ip_address(value)
        return False
    except ValueError:
        return True


def guarded_rules(text, strict=False):
    found = [Candidate(m.start(), m.end(), 'EMAIL', ('regex:email-v2',)) for m in EMAIL.finditer(text)]
    for match in PHONE.finditer(text):
        value = match.group()
        if not valid_phone(value):
            continue
        cue = PHONE_CUE.search(text[max(0, match.start()-64):match.start()])
        if cue and (not strict or cue.group().lower().strip().startswith(('phone', 'telephone', 'tel', 'mobile', 'cell', 'call'))):
            found.append(Candidate(match.start(), match.end(), 'PHONE', ('regex:phone-context-v2',)))
    return found


def combine(text, ner, policy):
    if policy not in POLICIES:
        raise ValueError('Unknown development policy.')
    if policy == 'legacy':
        return list(ner)+detect_rules(text)
    if policy == 'ner_only':
        return list(ner)
    kept = [span for span in ner if (span.label != 'EMAIL' or EMAIL.fullmatch(text[span.start:span.end]))
            and (span.label != 'PHONE' or valid_phone(text[span.start:span.end]))]
    rules = guarded_rules(text, strict=policy == 'phone_context_strict')
    if policy == 'email_guard':
        rules = [span for span in rules if span.label == 'EMAIL']
    return kept+rules
