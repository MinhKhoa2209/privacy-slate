import { act, renderHook, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useWorkspace } from '../src/app/useWorkspace';
import { api } from '../src/lib/api';
import type { Analysis, Preview } from '../src/lib/types';

const analysis: Analysis = { document_hash: 'a'.repeat(64), engine_version: 'test-only', mode: 'hybrid', offset_unit: 'unicode_code_point', warnings: [], spans: [{ id: 'a'.repeat(20), start: 0, end: 5, label: 'PERSON', group_id: 'g', placeholder: '[PERSON_1]', detectors: ['ner:self-trained'], confidence: null }] };
const preview: Preview = { document_hash: analysis.document_hash, masked_text: '[PERSON_1]', replaced_occurrences: 1, retained_occurrences: 0, unique_replacements: 1, warnings: [] };
function deferred<T>() { let resolve!: (value: T) => void; const promise = new Promise<T>(res => { resolve = res; }); return { promise, resolve }; }

describe('workspace request lifecycle', () => {
  it('discards an old analysis even if the transport ignores abort', async () => {
    const pending = deferred<Analysis>();
    vi.spyOn(api, 'analyze').mockReturnValue(pending.promise);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    let job!: Promise<void>;
    act(() => { job = result.current.analyze(); });
    act(() => result.current.changeText('Different text'));
    await act(async () => { pending.resolve(analysis); await job; });
    expect(result.current.analysis).toBeNull();
    expect(result.current.text).toBe('Different text');
    expect(result.current.preview).toBeNull();
  });
  it('invalidates output immediately and prevents stale preview after selection changes', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    const stale = deferred<Preview>(); const latest = deferred<Preview>();
    const render = vi.spyOn(api, 'render').mockReturnValueOnce(stale.promise).mockReturnValueOnce(latest.promise);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => { await result.current.analyze(); });
    await waitFor(() => expect(render).toHaveBeenCalledTimes(1));
    act(() => result.current.updateSelection([analysis.spans[0].id], false));
    expect(result.current.preview).toBeNull();
    await waitFor(() => expect(render).toHaveBeenCalledTimes(2));
    await act(async () => latest.resolve({ ...preview, masked_text: 'Alice', replaced_occurrences: 0, retained_occurrences: 1 }));
    await waitFor(() => expect(result.current.preview?.masked_text).toBe('Alice'));
    await act(async () => stale.resolve(preview));
    expect(result.current.preview?.masked_text).toBe('Alice');
    act(() => result.current.changeText('', true));
    expect(result.current.analysis).toBeNull(); expect(result.current.selected.size).toBe(0);
  });
  it('keeps text on failure and does not claim clipboard success', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: vi.fn().mockRejectedValue(new Error('denied')) } });
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => { await result.current.analyze(); });
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    await act(async () => { await result.current.copy(); });
    expect(result.current.copyStatus).toContain('Không thể');
    expect(result.current.text).toBe('Alice');
  });
  it('passes the exact output, including CRLF and emoji, to the clipboard API', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    const output = { ...preview, masked_text: '😀 [PERSON_1]\r\nEND  ' };
    vi.spyOn(api, 'render').mockResolvedValue(output);
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } });
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => { await result.current.analyze(); });
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    await act(async () => { await result.current.copy(); });
    expect(writeText).toHaveBeenCalledWith(output.masked_text);
    expect(result.current.copyStatus).toBe('Đã sao chép bản đã che.');
  });
});
