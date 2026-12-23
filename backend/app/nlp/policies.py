"""Pattern rules for e-mails and phone numbers that follow a cue ("call", "phone:")."""
import ipaddress
import re
from .detectors import EMAIL, PHONE, DATE
from .entities import Candidate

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


def guarded_rules(text):
    found = [Candidate(m.start(), m.end(), 'EMAIL', ('regex:email-v2',)) for m in EMAIL.finditer(text)]
    for match in PHONE.finditer(text):
        value = match.group()
        if not valid_phone(value):
            continue
        cue = PHONE_CUE.search(text[max(0, match.start()-64):match.start()])
        if cue:
            found.append(Candidate(match.start(), match.end(), 'PHONE', ('regex:phone-context-v2',)))
    return found
