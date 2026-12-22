"""NFC normalisation on a copy of the text, with offsets mapped back to the original.

The original text is never changed: detection runs on the NFC copy and every span is
mapped back to the code points of the input before it leaves the engine.
"""
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Normalized:
    text: str
    starts: tuple[int, ...] | None  # original start for each normalized code point (None: identity)
    ends: tuple[int, ...] | None    # original end for each normalized code point
    original_length: int

    def to_original(self, start: int, end: int) -> tuple[int, int]:
        if self.starts is None:
            return start, end
        if not 0 <= start < end <= len(self.text):
            raise ValueError('Span outside the normalized text.')
        return self.starts[start], self.ends[end - 1]


def _clusters(text):
    """Split into a base code point followed by its combining marks."""
    start = 0
    for i in range(1, len(text) + 1):
        if i == len(text) or not unicodedata.combining(text[i]):
            yield start, i
            start = i


def normalize(text: str) -> Normalized:
    if unicodedata.is_normalized('NFC', text):
        return Normalized(text, None, None, len(text))
    parts, starts, ends = [], [], []
    for a, b in _clusters(text):
        piece = unicodedata.normalize('NFC', text[a:b])
        parts.append(piece)
        starts.extend([a] * len(piece))
        ends.extend([b] * len(piece))
    return Normalized(''.join(parts), tuple(starts), tuple(ends), len(text))
