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
