import { act, renderHook, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useWorkspace } from '../src/app/useWorkspace';
import { api } from '../src/lib/api';
import { looksNonEnglish, selectionToCodePoints } from '../src/lib/offsets';
import type { Analysis, Entity, Preview } from '../src/lib/types';

const span = (id: string, start: number, end: number, detectors = ['ner:self-trained']): Entity => ({ id: id.repeat(20).slice(0, 20), start, end, label: 'PERSON', group_id: id, placeholder: '[PERSON_1]', detectors, confidence: null });
const analysis: Analysis = { document_hash: 'a'.repeat(64), engine_version: 't', mode: 'hybrid', offset_unit: 'unicode_code_point', warnings: [], spans: [span('a', 0, 5)] };
const preview: Preview = { document_hash: analysis.document_hash, masked_text: 'x', replaced_occurrences: 1, retained_occurrences: 0, unique_replacements: 1, warnings: [] };

describe('v3 workspace features', () => {
  it('sends the chosen sensitivity and re-analyzes when it changes', async () => {
    const analyze = vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice and Bob'));
    await act(async () => { await result.current.analyze(); });
    expect(analyze).toHaveBeenLastCalledWith('Alice and Bob', 'balanced', expect.anything());
    await act(async () => { result.current.setSensitivity('recall'); });
    await waitFor(() => expect(analyze).toHaveBeenLastCalledWith('Alice and Bob', 'recall', expect.anything()));
  });
  it('adds a manual span, keeps earlier choices and passes the mask style to render', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    const render = vi.spyOn(api, 'render').mockResolvedValue(preview);
    const annotate = vi.spyOn(api, 'annotate').mockResolvedValue({ document_hash: analysis.document_hash, spans: [span('a', 0, 5), span('b', 10, 13, ['manual'])] });
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice and Bob'));
    await act(async () => { await result.current.analyze(); });
    act(() => result.current.updateSelection([analysis.spans[0].id], false));
    await act(async () => { await result.current.addSpan(10, 13, 'PERSON'); });
    expect(annotate.mock.calls[0][2]).toEqual([{ start: 0, end: 5, label: 'PERSON', detectors: ['ner:self-trained'] }, { start: 10, end: 13, label: 'PERSON', detectors: ['manual'] }]);
    expect([...result.current.selected]).toEqual([span('b', 10, 13).id]);
    act(() => result.current.setStyle('partial'));
    await waitFor(() => expect(render.mock.calls.at(-1)?.[4]).toBe('partial'));
  });
});

describe('offset and language helpers', () => {
  it('maps a DOM selection to code points and ignores visual labels', () => {
    const container = document.createElement('div');
    container.innerHTML = '😀 Hi <mark>Ann<span data-skip>PERSON</span></mark> and Bob';
    document.body.appendChild(container);
    const textNode = container.lastChild as Text;
    const range = document.createRange();
    range.setStart(textNode, 5); range.setEnd(textNode, 8);
    window.getSelection()!.removeAllRanges(); window.getSelection()!.addRange(range);
    expect(selectionToCodePoints(container, '😀 Hi Ann and Bob')).toEqual({ start: 13, end: 16 });
  });
  it('flags Vietnamese text but not English', () => {
    expect(looksNonEnglish('Xin chào, tôi tên là Nguyễn Văn An, số điện thoại của tôi là')).toBe(true);
    expect(looksNonEnglish('Hello, my name is Alice and my phone number is 555-1234.')).toBe(false);
  });
});
