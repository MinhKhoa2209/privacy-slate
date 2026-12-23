import { forwardRef, useEffect, useMemo, type KeyboardEvent } from 'react';
import { codePointOffsets } from '../lib/offsets';
import { labelNames, type Entity, type Segment } from '../lib/types';

type Props = {
  text: string;
  spans: Entity[];
  selected: Set<string>;
  activeId: string | null;
  pageStarts?: Segment[];
  onActivate: (id: string) => void;
  onToggle: (id: string) => void;
  onRemove: (id: string) => void;
  onMarkRequest: () => void;
};

// The original text with detected spans. Keyboard: J/K or ↑/↓ move between spans, Space toggles masking,
// Delete removes a wrong span, M marks the highlighted text. Page labels are skipped by text selection.
export const DocumentView = forwardRef<HTMLDivElement, Props>(function DocumentView(
  {
    text,
    spans,
    selected,
    activeId,
    pageStarts = [],
    onActivate,
    onToggle,
    onRemove,
    onMarkRequest,
  },
  ref,
) {
  const offsets = useMemo(() => codePointOffsets(text), [text]);
  useEffect(() => {
    if (!activeId) return;
    const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    document
      .getElementById(`mark-${activeId}`)
      ?.scrollIntoView?.({ block: 'nearest', behavior: reducedMotion ? 'instant' : 'smooth' });
  }, [activeId]);
  const pieces: React.ReactNode[] = [];
  let position = 0;
  const pages = [...pageStarts];
  const plain = (start: number, end: number) => {
    while (pages.length && pages[0].start < end) {
      const page = pages.shift()!;
      if (page.start > start) {
        pieces.push(text.slice(offsets[start], offsets[page.start]));
        start = page.start;
      }
      pieces.push(
        <span key={`page-${page.start}`} className="page-label" data-skip aria-hidden="true">
          {page.label}
        </span>,
      );
    }
    pieces.push(text.slice(offsets[start], offsets[end]));
  };
  for (const span of spans) {
    plain(position, span.start);
    const on = selected.has(span.id);
    pieces.push(
      <mark
        key={span.id}
        id={`mark-${span.id}`}
        data-label={span.label}
        className={`mark ${on ? 'on' : 'off'} ${activeId === span.id ? 'active' : ''}`}
        title={`${labelNames[span.label]} · ${on ? 'will be masked' : 'kept'}`}
        onClick={() => onActivate(span.id)}
      >
        {text.slice(offsets[span.start], offsets[span.end])}
      </mark>,
    );
    position = span.end;
  }
  plain(position, Array.from(text).length);
  const index = spans.findIndex((s) => s.id === activeId);
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if ((k === 'j' || k === 'arrowdown') && spans.length) {
      e.preventDefault();
      onActivate(spans[Math.min(spans.length - 1, index + 1)].id);
    } else if ((k === 'k' || k === 'arrowup') && spans.length) {
      e.preventDefault();
      onActivate(spans[Math.max(0, index - 1)].id);
    } else if (k === ' ' && activeId) {
      e.preventDefault();
      onToggle(activeId);
    } else if ((k === 'delete' || k === 'backspace') && activeId) {
      e.preventDefault();
      onRemove(activeId);
    } else if (k === 'm') {
      e.preventDefault();
      onMarkRequest();
    }
  };
  const active = spans[index];
  return (
    <div
      ref={ref}
      className="document-text"
      tabIndex={0}
      role="region"
      data-testid="document-view"
      aria-label="Original text. J/K moves between items, Space toggles masking, Delete removes an item, M marks the selected text."
      aria-describedby="active-span"
      onKeyDown={onKeyDown}
      onMouseUp={onMarkRequest}
    >
      {pieces}
      <span id="active-span" className="sr-only" data-skip>
        {active
          ? `Item ${index + 1}/${spans.length}: ${labelNames[active.label]}, ${selected.has(active.id) ? 'will be masked' : 'kept'}`
          : ''}
      </span>
    </div>
  );
});
