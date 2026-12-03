import { describe, expect, it } from 'vitest';
import { codePointCount, codePointOffsets, codePointSlice } from '../src/lib/offsets';

describe('Python code point offsets in a UTF-16 browser', () => {
  it('handles emoji, combining accents, CRLF and names without changing text', () => {
    const text = '😀 e\u0301 Alice\r\n𝄞 Bob';
    expect(codePointCount(text)).toBe(17);
    expect(codePointSlice(text, 5, 10)).toBe('Alice');
    expect(codePointSlice(text, 12, 13)).toBe('𝄞');
    expect(codePointSlice(text, 10, 12)).toBe('\r\n');
    expect(codePointOffsets('😀A')).toEqual([0, 2, 3]);
  });
  it('rejects malformed or out-of-range boundaries rather than truncating', () => {
    expect(() => codePointSlice('😀A', 0, 3)).toThrow(RangeError);
    expect(() => codePointSlice('A', -1)).toThrow(RangeError);
    expect(() => codePointSlice('A', 0.5)).toThrow(RangeError);
    expect(codePointSlice('A', 1)).toBe('');
  });
});
