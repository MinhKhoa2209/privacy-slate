import re
from .entities import Candidate

EMAIL = re.compile(r'(?<![\w.+-])[A-Za-z0-9.!#$%&\'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+(?![\w-])')
PHONE = re.compile(r'(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)|\d{2,4})(?:[ .-]?\d){5,12}(?!\w)')
DATE = re.compile(r'^\d{2,4}[-/.]\d{1,2}[-/.]\d{2,4}$')


def candidates_from_doc(doc, labels=('PERSON', 'EMAIL', 'PHONE')) -> list[Candidate]:
    return [Candidate(e.start_char, e.end_char, e.label_, ('ner:self-trained',)) for e in doc.ents if e.label_ in labels]
