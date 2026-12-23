const pages = (warning: string) => warning.split(':')[1].replaceAll(',', ', ');

export function documentWarning(warning: string): string {
  if (warning.startsWith('EMPTY_PAGES:'))
    return `No text was found on page ${pages(warning)}. Pictures on these pages were not checked.`;
  if (warning.startsWith('OCR_LOW_CONFIDENCE:'))
    return `OCR was unsure about page ${pages(warning)}. Check the text against the original.`;
  const messages: Record<string, string> = {
    NON_ENGLISH_TEXT:
      'Part of this text is not in English. The app reads English only and will miss sensitive data there, so check those parts yourself.',
    GARBLED_TEXT:
      'The extracted text has unreadable characters. Check it before you continue.',
    TEXT_BOXES_SKIPPED:
      'Text boxes were not searched. In a DOCX export, selected values are still replaced inside them.',
    OCR_USED:
      'This document was read by OCR, so some characters may be wrong. Compare it with the original. Only TXT export is available.',
    PARTIAL_MASK_KEEPS_FRAGMENTS:
      'Partial masking still shows part of the original value. Consider this before sharing.',
    SURROGATES_ARE_FAKE_VALUES: 'The masked copy uses fake values. State clearly that the data was replaced.',
    DETECTED_ENTITIES_RETAINED_BY_SELECTION:
      'Some detected items are kept visible in the masked copy.',
    NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE:
      'No supported type of information was found. Read the text and mark anything that was missed.',
    OVERLAPPING_CANDIDATES_RESOLVED:
      'Some detected items overlapped and the app kept one of each. Check the marked items.',
    REGEX_DIAGNOSTIC_ONLY_PERSON_NOT_ANALYZED:
      'This run used diagnostic rules only and did not look for names.',
  };
  return (
    messages[warning] ??
    'The app raised a warning about this document. Compare the text with the original before you share it.'
  );
}
