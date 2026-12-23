import { useEffect, useMemo, useRef, useState } from 'react';
import { ChevronDown, ChevronRight, ListFilter, LocateFixed, Search, X } from 'lucide-react';
import type { WorkspaceState } from '../app/useWorkspace';
import { codePointOffsets } from '../lib/offsets';
import {
  detectorName,
  labelNames,
  labels,
  number,
  type Entity,
  type Label,
  type Segment,
} from '../lib/types';

function GroupBox({
  all,
  some,
  label,
  disabled,
  onChange,
}: {
  all: boolean;
  some: boolean;
  label: string;
  disabled: boolean;
  onChange: (v: boolean) => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (ref.current) ref.current.indeterminate = some && !all;
  }, [all, some]);
  return (
    <input
      ref={ref}
      type="checkbox"
      checked={all}
      aria-label={label}
      disabled={disabled}
      onChange={(e) => onChange(e.target.checked)}
    />
  );
}
const where = (segments: Segment[], start: number) =>
  segments.find((s) => s.start <= start && start < s.end)?.label;

export function Inspector({
  s,
  segments,
  onLocate,
}: {
  s: WorkspaceState;
  segments: Segment[];
  onLocate: () => void;
}) {
  const spans = s.analysis?.spans ?? [];
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState<Label | ''>('');
  const [order, setOrder] = useState<'position' | 'type'>('position');
  const listRef = useRef<HTMLDivElement>(null);
  const offsets = useMemo(() => codePointOffsets(s.text), [s.text]);
  const textSlice = (start: number, end: number) => s.text.slice(offsets[start], offsets[end]);
  const groups = useMemo(() => {
    const values = new Map<string, Entity[]>();
    for (const span of spans)
      values.set(span.group_id, [...(values.get(span.group_id) ?? []), span]);
    const result = [...values.values()].filter(
      (items) =>
        (!filter || items[0].label === filter) &&
        s.text
          .slice(offsets[items[0].start], offsets[items[0].end])
          .toLocaleLowerCase('en')
          .includes(search.toLocaleLowerCase('en')),
    );
    return result.sort((a, b) =>
      order === 'type'
        ? labels.indexOf(a[0].label) - labels.indexOf(b[0].label) || a[0].start - b[0].start
        : a[0].start - b[0].start,
    );
  }, [spans, filter, search, order, s.text, offsets]);
  const activeGroup = spans.find((e) => e.id === s.activeId)?.group_id;
  useEffect(() => {
    if (activeGroup)
      listRef.current
        ?.querySelector(`[data-group="${activeGroup}"]`)
        ?.scrollIntoView?.({ block: 'nearest' });
  }, [activeGroup]);
  const blocked = s.editing || s.extracting || s.analyzing || s.exporting;
  const locate = (id: string) => {
    s.setActiveId(id);
    onLocate();
  };
  return (
    <aside className="inspector panel" aria-labelledby="inspector-title">
      <div className="panel-heading">
        <ListFilter size={18} />
        <h2 id="inspector-title">Detected items</h2>
        <span className="count-badge">{number(spans.length)}</span>
      </div>
      <div className="inspector-tools">
        {spans.length > 0 && (
          <>
            <label className="search-field">
              <Search size={15} />
              <input
                aria-label="Search detected values"
                placeholder="Search the list…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </label>
            <div className="inspector-filters">
              <select
                aria-label="Filter by type"
                value={filter}
                onChange={(e) => setFilter(e.target.value as Label | '')}
              >
                <option value="">All types</option>
                {labels
                  .filter((l) => spans.some((e) => e.label === l))
                  .map((l) => (
                    <option key={l} value={l}>
                      {labelNames[l]}
                    </option>
                  ))}
              </select>
              <select
                aria-label="Sort items"
                value={order}
                onChange={(e) => setOrder(e.target.value as typeof order)}
              >
                <option value="position">By position</option>
                <option value="type">By type</option>
              </select>
            </div>
            <div className="bulk-actions">
              <button
                type="button"
                disabled={blocked}
                onClick={() =>
                  s.updateSelection(
                    spans.map((e) => e.id),
                    true,
                  )
                }
              >
                Mask all
              </button>
              <button
                type="button"
                disabled={blocked}
                onClick={() =>
                  s.updateSelection(
                    spans.map((e) => e.id),
                    false,
                  )
                }
              >
                Keep all
              </button>
            </div>
          </>
        )}
      </div>
      <div className="entity-list" ref={listRef}>
        {!spans.length && (
          <div className="empty-list">
            <Search size={24} />
            <h3>Nothing found</h3>
            <p>You can select text in the document and mark anything that was missed.</p>
          </div>
        )}
        {spans.length > 0 && !groups.length && (
          <div className="empty-list">
            <p>No matching values.</p>
            <button
              className="text-button"
              type="button"
              onClick={() => {
                setSearch('');
                setFilter('');
              }}
            >
              Clear filters
            </button>
          </div>
        )}
        {groups.map((items) => {
          const first = items[0];
          const value = textSlice(first.start, first.end);
          const selectedCount = items.filter((e) => s.selected.has(e.id)).length;
          const all = selectedCount === items.length;
          const some = selectedCount > 0;
          const isOpen = expanded.has(first.group_id);
          const isActive = activeGroup === first.group_id;
          const location = where(segments, first.start);
          return (
            <section
              key={first.group_id}
              data-group={first.group_id}
              data-label={first.label}
              className={`entity-item ${isActive ? 'active' : ''} ${some ? '' : 'kept'}`}
              aria-label={`${labelNames[first.label]}: ${value}`}
            >
              <div className="entity-main">
                <GroupBox
                  all={all}
                  some={some}
                  label={`Mask ${value}`}
                  disabled={blocked}
                  onChange={(v) =>
                    s.updateSelection(
                      items.map((e) => e.id),
                      v,
                    )
                  }
                />
                <button
                  className="entity-value"
                  type="button"
                  aria-current={isActive ? 'true' : undefined}
                  onClick={() => locate(first.id)}
                >
                  <span>{value}</span>
                  <small>
                    {labelNames[first.label]}
                    <span>
                      {items.length > 1 ? `· ${items.length} times` : ''}
                      {location ? ` · ${location}` : ''}
                    </span>
                    <span className="entity-state">
                      {all
                        ? 'Will be masked'
                        : some
                          ? `${selectedCount} of ${items.length} will be masked`
                          : 'Kept'}
                    </span>
                  </small>
                </button>
                <button
                  className="icon-btn"
                  type="button"
                  aria-label={`Details for ${value}`}
                  aria-expanded={isOpen}
                  onClick={() =>
                    setExpanded((prev) => {
                      const next = new Set(prev);
                      if (isOpen) next.delete(first.group_id);
                      else next.add(first.group_id);
                      return next;
                    })
                  }
                >
                  {isOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                </button>
              </div>
              {isOpen && (
                <div className="entity-details">
                  <p className="replacement">
                    Placeholder <code>{first.placeholder}</code>
                  </p>
                  <ol>
                    {items.map((e, i) => (
                      <li key={e.id}>
                        <div className="occurrence-head">
                          <label>
                            <input
                              type="checkbox"
                              aria-label={`Mask occurrence ${i + 1} of ${value}`}
                              checked={s.selected.has(e.id)}
                              disabled={blocked}
                              onChange={(ev) => s.updateSelection([e.id], ev.target.checked)}
                            />
                            {where(segments, e.start) ?? `Occurrence ${i + 1}`}
                            <span className="decision">
                              {s.selected.has(e.id) ? 'Will be masked' : 'Kept'}
                            </span>
                          </label>
                          <button
                            className="icon-btn"
                            type="button"
                            aria-label={`Show occurrence ${i + 1} of ${value} in the text`}
                            onClick={() => locate(e.id)}
                          >
                            <LocateFixed size={15} />
                          </button>
                        </div>
                        <p className="context">
                          …{textSlice(Math.max(0, e.start - 25), e.start)}
                          <mark>{textSlice(e.start, e.end)}</mark>
                          {textSlice(e.end, Math.min(offsets.length - 1, e.end + 25))}…
                        </p>
                        <button
                          className="text-button remove-entity"
                          disabled={blocked}
                          type="button"
                          onClick={() => void s.removeSpans([e.id])}
                        >
                          <X size={13} />
                          Not sensitive
                        </button>
                      </li>
                    ))}
                  </ol>
                  <p className="text-secondary text-small">
                    Found by:{' '}
                    {[...new Set(items.flatMap((e) => e.detectors).map(detectorName))].join(', ') ||
                      'Unknown'}
                  </p>
                </div>
              )}
            </section>
          );
        })}
      </div>
      <p className="inspector-foot">
        Select a value to see it in the document. Clear its checkbox to keep it in the export.
      </p>
    </aside>
  );
}
