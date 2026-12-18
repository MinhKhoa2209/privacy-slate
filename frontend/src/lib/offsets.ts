// Python offsets count Unicode code points; JS string offsets count UTF-16 units.
export function codePointOffsets(text: string): number[] {
  const offsets = [0];
  for (const character of text) offsets.push(offsets[offsets.length - 1] + character.length);
  return offsets;
}
export function codePointSlice(text: string, start: number, end?: number): string {
  const offsets = codePointOffsets(text);
  if (!Number.isInteger(start) || start < 0 || start >= offsets.length || (end !== undefined && (!Number.isInteger(end) || end < start || end >= offsets.length))) throw new RangeError('Invalid code point boundary');
  return text.slice(offsets[start], end === undefined ? undefined : offsets[end]);
}
export function codePointCount(text: string): number { return Array.from(text).length; }

// Convert the current DOM selection inside `container` to code-point offsets of `text`.
// Nodes marked data-skip (visual labels) are not part of the document text.
export function selectionToCodePoints(container: HTMLElement, text: string): { start: number; end: number } | null {
  const selection = window.getSelection();
  if (!selection || selection.rangeCount === 0 || selection.isCollapsed) return null;
  const range = selection.getRangeAt(0);
  if (!container.contains(range.startContainer) || !container.contains(range.endContainer)) return null;
  let utf16 = 0; let start = -1; let end = -1;
  const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, { acceptNode: node => node.parentElement?.closest('[data-skip]') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const length = node.textContent?.length ?? 0;
    if (node === range.startContainer) start = utf16 + range.startOffset;
    if (node === range.endContainer) end = utf16 + range.endOffset;
    utf16 += length;
  }
  if (start < 0 || end < 0 || end <= start) return null;
  while (start < end && /\s/.test(text[start])) start++;
  while (end > start && /\s/.test(text[end - 1])) end--;
  if (end <= start) return null;
  const offsets = codePointOffsets(text);
  const cpStart = offsets.indexOf(start); const cpEnd = offsets.indexOf(end);
  return cpStart < 0 || cpEnd < 0 ? null : { start: cpStart, end: cpEnd };
}

// Rough script check: model and rules support English only.
export function looksNonEnglish(text: string): boolean {
  const letters = text.match(/\p{L}/gu) ?? [];
  if (letters.length < 20) return false;
  const marked = letters.filter(c => /[\u00C0-\u024F\u1E00-\u1EFF]/.test(c) || !/[\u0000-\u024F\u1E00-\u1EFF]/.test(c)).length;
  return marked / letters.length > 0.08;
}
