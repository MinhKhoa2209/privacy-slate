"""Run every file in data/samples through extraction, detection and export, and compare with expected.json.

  python backend/scripts/check_samples.py [--mode recall]

A quick manual check after a change, not an accuracy measurement. Scanned files need Tesseract.
"""
try:
    from _bootstrap import ROOT
except ImportError:  # imported by the tests
    from backend.scripts._bootstrap import ROOT
import argparse
from collections import Counter
import json
import sys

from backend.app.documents import ExtractionError, extract, tesseract
from backend.app.export import mask_docx, redact_pdf
from backend.app.nlp import engine
from backend.app.nlp.pseudonymizer import annotate, replacements
from backend.app.nlp.span_resolver import resolve
from backend.app.services.model_registry import ModelRegistry

SAMPLES = ROOT / 'data/samples'


def check(nlp, name, item, mode='balanced'):
    data = (SAMPLES / name).read_bytes()
    document = extract(data)
    text = document['text']
    spans, _ = resolve(text, engine.analyze(text, nlp, mode))
    result = {'warnings': document['warnings'] + engine.language_warnings(text), 'text': text}
    found = Counter((s.label, text[s.start:s.end]) for s in spans)
    if name.endswith('combining_accents.txt'):  # extraction composes accents (NFC)
        import unicodedata
        item = {**item, 'expected': [{**e, 'text': unicodedata.normalize('NFC', e['text'])} for e in item['expected']]}
    expected = Counter((e['label'], e['text']) for e in item['expected'] if e['label'] in engine.SERVED)
    result.update(found=sum(found.values()), missed=sorted((expected - found).elements()), extra=sorted((found - expected).elements()))
    if item.get('export'):
        chosen, _ = replacements(text, spans, [e['id'] for e in annotate(text, spans)])
        try:
            (mask_docx if name.endswith('.docx') else redact_pdf)(data, chosen)
            result['export'] = 'OK'
        except ExtractionError as error:
            result['export'] = error.code
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--mode', choices=engine.SENSITIVITY, default='balanced')
    args = p.parse_args()
    registry = ModelRegistry()
    registry.load()
    if not registry.ready:
        sys.exit(f'Model not ready: {registry.failure}')
    problems = 0
    for name, item in json.loads((SAMPLES / 'expected.json').read_text(encoding='utf-8'))['files'].items():
        if item.get('ocr') and tesseract() is None:
            print(f'skip  {name} (needs Tesseract)')
            continue
        r = check(registry.nlp, name, item, args.mode)
        broken = r.get('export') != item.get('export') or ('NON_ENGLISH_TEXT' in r['warnings']) != (item.get('warning') == 'NON_ENGLISH_TEXT')
        problems += broken
        print(f"{'FAIL' if broken else 'ok'}  {name}: {r['found']} found, missed {r['missed']}, extra {r['extra']}, "
              f"warnings {r['warnings']}, export {r.get('export')}")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
