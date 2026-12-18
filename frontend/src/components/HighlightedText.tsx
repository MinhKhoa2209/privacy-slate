import { forwardRef, useMemo } from 'react';
import { codePointOffsets } from '../lib/offsets';
import { labelNames, type Entity } from '../lib/types';

export const HighlightedText = forwardRef<HTMLDivElement, { text: string; spans: Entity[]; selected: Set<string>; onSelectText?: () => void }>(function HighlightedText({ text, spans, selected, onSelectText }, ref) {
  const offsets = useMemo(() => codePointOffsets(text), [text]);
  const pieces: React.ReactNode[] = [];
  let position = 0;
  for (const span of spans) {
    pieces.push(text.slice(offsets[position], offsets[span.start]));
    pieces.push(<mark key={span.id} id={`span-${span.id}`} tabIndex={-1} className={`entity-mark ${span.label.toLowerCase()} ${selected.has(span.id) ? '' : 'retained'}`} title={`${labelNames[span.label]} · ${selected.has(span.id) ? 'Đã chọn che' : 'Giữ nguyên'}${span.confidence == null ? '' : ` · độ tin cậy ${Math.round(span.confidence * 100)}%`}`}>
      {text.slice(offsets[span.start], offsets[span.end])}<span className="mark-label" data-skip aria-hidden="true">{span.label}</span>
    </mark>);
    position = span.end;
  }
  pieces.push(text.slice(offsets[position]));
  return <div ref={ref} className="highlighted-text document-body" data-testid="highlighted-text" aria-label="Văn bản có đánh dấu" onMouseUp={onSelectText} onKeyUp={onSelectText}>{pieces}</div>;
});
