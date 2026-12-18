import { useEffect, useMemo, useRef, useState } from 'react';
import { CheckCheck, ChevronDown, LocateFixed, ScanText, X } from 'lucide-react';
import type { Entity } from '../lib/types';
import { labelNames } from '../lib/types';
import { codePointSlice } from '../lib/offsets';

function GroupCheckbox({ all, some, label, onChange }: { all: boolean; some: boolean; label: string; onChange: (checked: boolean) => void }) {
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => { if (ref.current) ref.current.indeterminate = some && !all; }, [all, some]);
  return <input ref={ref} type="checkbox" checked={all} aria-label={label} onChange={e => onChange(e.target.checked)} />;
}
export function EntityReview({ text, spans, selected, update, locate, remove }: { text: string; spans: Entity[]; selected: Set<string>; update: (ids: string[], checked: boolean) => void; locate: (id: string) => void; remove?: (ids: string[]) => void }) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const groups = useMemo(() => {
    const mapping = new Map<string, Entity[]>();
    for (const span of spans) mapping.set(span.group_id, [...(mapping.get(span.group_id) ?? []), span]);
    return [...mapping.values()];
  }, [spans]);
  const ids = spans.map(e => e.id);
  return <section className="panel review-panel" aria-labelledby="review-heading">
    <div className="panel-heading review-heading"><div className="heading-label"><ScanText size={19} /><h2 id="review-heading">Thông tin được phát hiện</h2><span className="count-badge">{spans.length}</span></div>
      <div className="inline-actions"><button type="button" className="text-button" onClick={() => update(ids, true)}>Chọn tất cả</button><span aria-hidden="true">/</span><button type="button" className="text-button muted" onClick={() => update(ids, false)}>Bỏ chọn tất cả</button></div>
    </div>
    <div className="review-summary"><CheckCheck size={16} /><span>Đang chọn <strong>{selected.size}/{spans.length}</strong> lần xuất hiện. Mở một nhóm để chọn từng vị trí.</span></div>
    <div className="entity-groups">
      {groups.map(group => {
        const first = group[0]; const all = group.every(e => selected.has(e.id)); const some = group.some(e => selected.has(e.id));
        const value = codePointSlice(text, first.start, first.end);
        const open = expanded.has(first.group_id);
        const sources = [...new Set(group.flatMap(e => e.detectors).map(source => source === 'manual' ? 'Thủ công' : source.startsWith('ner:') ? 'NER tự train' : 'Quy tắc'))].join(' + ');
        const confidences = group.map(e => e.confidence).filter((c): c is number => c != null);
        const confidence = confidences.length ? Math.min(...confidences) : null;
        return <div key={first.group_id} className="entity-group">
          <div className="group-main"><GroupCheckbox all={all} some={some} label={`Che tất cả ${value}`} onChange={checked => update(group.map(e => e.id), checked)} />
            <span className={`type-badge ${first.label.toLowerCase()}`}>{first.label}</span>
            <span className="entity-value" title={value}>{value}</span><code className="placeholder-label">{first.placeholder}</code>
            <span className="entity-source">{sources}{confidence != null && <span className={`confidence ${confidence < 0.6 ? 'low' : ''}`} title="Độ tin cậy thấp nhất trong nhóm"> · {Math.round(confidence * 100)}%</span>}</span>
            <button className={`occurrence-button ${open ? 'open' : ''}`} aria-expanded={open} aria-controls={`group-${first.group_id}`} onClick={() => setExpanded(previous => { const next = new Set(previous); if (open) next.delete(first.group_id); else next.add(first.group_id); return next; })}>{group.length} lần <ChevronDown size={15} /></button>
          </div>
          {open && <div id={`group-${first.group_id}`} className="occurrences">{group.map((span, index) => <div key={span.id} className="occurrence">
            <label><input type="checkbox" checked={selected.has(span.id)} onChange={e => update([span.id], e.target.checked)} aria-label={`Che ${value}, lần ${index + 1}`} /><span>Lần {index + 1}</span></label>
            <span className="occurrence-context">…{codePointSlice(text, Math.max(0, span.start - 28), span.start)}<strong>{codePointSlice(text, span.start, span.end)}</strong>{codePointSlice(text, span.end, Math.min(Array.from(text).length, span.end + 28))}…</span>
            <button className="icon-button" title="Xem trong văn bản" aria-label={`Xem vị trí ${index + 1} của ${value}`} onClick={() => locate(span.id)}><LocateFixed size={16} /></button>
            {remove && <button className="icon-button" title="Xóa vùng này (không phải thông tin cá nhân)" aria-label={`Xóa vị trí ${index + 1} của ${value}`} onClick={() => remove([span.id])}><X size={16} /></button>}
          </div>)}</div>}
        </div>;
      })}
    </div>
    <p className="panel-footnote">Lựa chọn áp dụng cho văn bản hiện tại. Cùng một giá trị dùng cùng placeholder; không xác nhận đó là cùng một người.</p>
  </section>;
}
