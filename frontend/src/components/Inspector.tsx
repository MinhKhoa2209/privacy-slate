import { useEffect, useMemo, useRef, useState } from 'react';
import { ChevronRight, ChevronUp, Copy, Download, LocateFixed, X, FileDown } from 'lucide-react';
import type { WorkspaceState } from '../app/useWorkspace';
import { codePointSlice } from '../lib/offsets';
import { detectorName, labelNames, labels, styleNames, type Entity, type Label, type MaskStyle, type Segment } from '../lib/types';

function GroupBox({ all, some, label, onChange }: { all: boolean; some: boolean; label: string; onChange: (v: boolean) => void }) {
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => { if (ref.current) ref.current.indeterminate = some && !all; }, [all, some]);
  return <input ref={ref} type="checkbox" checked={all} aria-label={label} onChange={e => onChange(e.target.checked)} />;
}
const where = (segments: Segment[], start: number) => segments.find(s => s.start <= start && start < s.end)?.label;

export function Inspector({ s, segments }: { s: WorkspaceState; segments: Segment[] }) {
  const spans = s.analysis?.spans ?? [];
  const [open, setOpen] = useState<Set<string>>(new Set());
  const [expanded, setExpanded] = useState(false); // bottom sheet state on narrow screens
  const listRef = useRef<HTMLDivElement>(null);
  const groups = useMemo(() => {
    const byLabel = new Map<Label, Map<string, Entity[]>>();
    for (const span of spans) {
      const values = byLabel.get(span.label) ?? new Map<string, Entity[]>();
      values.set(span.group_id, [...(values.get(span.group_id) ?? []), span]);
      byLabel.set(span.label, values);
    }
    return labels.filter(l => byLabel.has(l)).map(l => ({ label: l, values: [...byLabel.get(l)!.values()] }));
  }, [spans]);
  const active = spans.find(e => e.id === s.activeId);
  useEffect(() => {
    if (!active) return;
    setOpen(prev => prev.has(active.group_id) ? prev : new Set(prev).add(active.group_id));
    requestAnimationFrame(() => listRef.current?.querySelector(`[data-group="${active.group_id}"]`)?.scrollIntoView?.({ block: 'nearest' }));
  }, [active]);
  const masked = spans.filter(e => s.selected.has(e.id)).length;
  return <aside className={`inspector ${expanded ? 'expanded' : ''}`} aria-labelledby="inspector-title">
    <button type="button" className="sheet-toggle" aria-expanded={expanded} aria-controls="inspector-list" onClick={() => setExpanded(v => !v)}>
      <ChevronUp size={16} aria-hidden="true" />{expanded ? 'Thu gọn danh sách' : 'Mở danh sách vùng'}
    </button>
    <div className="inspector-head">
      <h2 id="inspector-title">{spans.length} vùng <span>· đang che {masked}</span></h2>
      {spans.length > 0 && <div className="quiet-actions">
        <button type="button" className="link" onClick={() => s.updateSelection(spans.map(e => e.id), true)}>Che tất cả</button>
        <button type="button" className="link" onClick={() => s.updateSelection(spans.map(e => e.id), false)}>Bỏ chọn</button>
      </div>}
    </div>
    <div className="entity-list" id="inspector-list" ref={listRef}>
      {!spans.length && <p className="muted pad">Không có vùng nào. Bạn vẫn có thể bôi đen một đoạn trong văn bản và nhấn M để tự đánh dấu.</p>}
      {groups.map(group => <section key={group.label} className="label-group" aria-label={labelNames[group.label]}>
        <h3><span className="swatch" data-label={group.label} />{labelNames[group.label]} <span className="count">{group.values.reduce((n, v) => n + v.length, 0)}</span></h3>
        {group.values.map(items => {
          const first = items[0]; const value = codePointSlice(s.text, first.start, first.end);
          const all = items.every(e => s.selected.has(e.id)); const some = items.some(e => s.selected.has(e.id));
          const isOpen = open.has(first.group_id); const isActive = items.some(e => e.id === s.activeId);
          const sources = [...new Set(items.flatMap(e => e.detectors).map(detectorName))].join(', ');
          return <div key={first.group_id} data-group={first.group_id} className={`value-row ${isActive ? 'active' : ''} ${all ? '' : 'kept'}`}>
            <div className="value-main">
              <GroupBox all={all} some={some} label={`Che ${value}`} onChange={v => s.updateSelection(items.map(e => e.id), v)} />
              <button type="button" className="value" onClick={() => s.setActiveId(first.id)} title={`Xem trong văn bản · ${sources}`}>{value}</button>
              <code>{first.placeholder}</code>
              <button type="button" className={`disclose ${isOpen ? 'open' : ''}`} aria-expanded={isOpen} aria-label={`${items.length} lần xuất hiện của ${value}`}
                onClick={() => setOpen(prev => { const n = new Set(prev); if (isOpen) n.delete(first.group_id); else n.add(first.group_id); return n; })}>
                {items.length}<ChevronRight size={14} /></button>
            </div>
            {isOpen && <ol className="occurrences">{items.map((e, i) => <li key={e.id} className={e.id === s.activeId ? 'active' : ''}>
              <input type="checkbox" checked={s.selected.has(e.id)} onChange={ev => s.updateSelection([e.id], ev.target.checked)} aria-label={`Che lần ${i + 1}`} />
              <span className="context">{where(segments, e.start) && <b>{where(segments, e.start)} · </b>}…{codePointSlice(s.text, Math.max(0, e.start - 24), e.start)}<mark data-label={e.label}>{codePointSlice(s.text, e.start, e.end)}</mark>{codePointSlice(s.text, e.end, Math.min(Array.from(s.text).length, e.end + 24))}…</span>
              <button type="button" className="icon" aria-label={`Xem lần ${i + 1} trong văn bản`} title="Xem trong văn bản" onClick={() => s.setActiveId(e.id)}><LocateFixed size={15} /></button>
              <button type="button" className="icon" aria-label={`Xóa lần ${i + 1} khỏi danh sách`} title="Không phải thông tin nhạy cảm" onClick={() => void s.removeSpans([e.id])}><X size={15} /></button>
            </li>)}<li className="source">Nguồn: {sources}</li></ol>}
          </div>;
        })}
      </section>)}
    </div>
    <div className="export">
      <label className="field"><span>Cách che</span>
        <select value={s.style} onChange={e => s.setStyle(e.target.value as MaskStyle)}>{(Object.keys(styleNames) as MaskStyle[]).map(k => <option key={k} value={k}>{styleNames[k]}</option>)}</select>
      </label>
      {s.style === 'partial' && <p className="warn-text">Che một phần vẫn để lộ chữ cái đầu, tên miền hoặc vài số cuối.</p>}
      {s.style === 'surrogate' && <p className="warn-text">Giá trị giả có thể bị tưởng là thật. Hãy ghi rõ văn bản đã được ẩn danh.</p>}
      <div className="row">
        <button type="button" className="btn primary" disabled={!s.preview || s.rendering} onClick={s.copy}><Copy size={16} />Sao chép bản đã che</button>
        <button type="button" className="btn" disabled={!s.preview || s.rendering} onClick={s.download} title={s.downloadName}><Download size={16} />Tải .txt</button>
      </div>
      {s.exportKind && <button type="button" className="btn wide" disabled={!s.preview || s.rendering || s.exporting || !s.selected.size} onClick={() => void s.exportOriginal()} title={s.exportName}>
        <FileDown size={16} />{s.exporting ? 'Đang tạo tệp…' : s.exportKind === 'docx' ? 'Tải .docx đã che (giữ định dạng)' : 'Tải PDF đã che (dạng ảnh)'}</button>}
      {s.exportKind === 'pdf' && <p className="muted small">PDF được vẽ lại thành ảnh, vùng che tô đen; chữ gốc không còn trong tệp nên không tìm kiếm được.</p>}
      {s.source.kind === 'file' && !s.exportKind && <p className="muted small">Bản đã che là văn bản trích xuất. Tệp gốc không bị sửa.</p>}
    </div>
  </aside>;
}
