import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { DocumentView } from '../src/components/DocumentView';
import type { Entity } from '../src/lib/types';

const span = (id: string, start: number, end: number): Entity => ({ id, start, end, label: 'PERSON', group_id: id, placeholder: '[PERSON_1]', detectors: [], confidence: null });
describe('DocumentView', () => {
  it('keeps every character, places marks by code point and supports keyboard review', () => {
    const text = '😀 An gặp Bình\r\nEND';
    const spans = [span('a', 2, 4), span('b', 9, 13)];
    const onActivate = vi.fn(); const onToggle = vi.fn(); const onRemove = vi.fn();
    render(<DocumentView text={text} spans={spans} selected={new Set(['a'])} activeId="a" onActivate={onActivate} onToggle={onToggle} onRemove={onRemove} onMarkRequest={() => undefined} />);
    const view = screen.getByTestId('document-view');
    const visible = Array.from(view.childNodes).filter(n => !(n instanceof HTMLElement && n.id === 'active-span'))
      .map(n => n instanceof HTMLElement ? Array.from(n.childNodes).filter(c => !(c instanceof HTMLElement && c.dataset.skip !== undefined)).map(c => c.textContent).join('') : n.textContent).join('');
    expect(visible).toBe(text);
    expect(document.getElementById('mark-a')?.firstChild?.textContent).toBe('An');
    expect(document.getElementById('mark-b')?.className).toContain('off');
    fireEvent.keyDown(view, { key: 'j' }); expect(onActivate).toHaveBeenCalledWith('b');
    fireEvent.keyDown(view, { key: ' ' }); expect(onToggle).toHaveBeenCalledWith('a');
    fireEvent.keyDown(view, { key: 'Delete' }); expect(onRemove).toHaveBeenCalledWith('a');
  });
});
