import { act, renderHook, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useWorkspace } from '../src/app/useWorkspace';
import { api } from '../src/lib/api';
import type { Analysis, Extracted, Preview } from '../src/lib/types';

const analysis: Analysis = {
  document_hash: 'a'.repeat(64),
  engine_version: 'test-only',
  mode: 'hybrid',
  offset_unit: 'unicode_code_point',
  warnings: [],
  spans: [
    {
      id: 'a'.repeat(20),
      start: 0,
      end: 5,
      label: 'PERSON',
      group_id: 'g',
      placeholder: '[PERSON_1]',
      detectors: ['ner:self-trained'],
      confidence: null,
    },
  ],
};
const preview: Preview = {
  document_hash: analysis.document_hash,
  masked_text: '[PERSON_1]',
  replaced_occurrences: 1,
  retained_occurrences: 0,
  unique_replacements: 1,
  warnings: [],
};
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

describe('workspace request lifecycle', () => {
  it('discards an old analysis even if the transport ignores abort', async () => {
    const pending = deferred<Analysis>();
    vi.spyOn(api, 'analyze').mockReturnValue(pending.promise);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    let job!: Promise<void>;
    act(() => {
      job = result.current.analyze();
    });
    act(() => result.current.changeText('Different text'));
    await act(async () => {
      pending.resolve(analysis);
      await job;
    });
    expect(result.current.analysis).toBeNull();
    expect(result.current.text).toBe('Different text');
    expect(result.current.preview).toBeNull();
  });
  it('invalidates output immediately and prevents stale preview after selection changes', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    const stale = deferred<Preview>();
    const latest = deferred<Preview>();
    const render = vi
      .spyOn(api, 'render')
      .mockReturnValueOnce(stale.promise)
      .mockReturnValueOnce(latest.promise);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => {
      await result.current.analyze();
    });
    await waitFor(() => expect(render).toHaveBeenCalledTimes(1));
    act(() => result.current.updateSelection([analysis.spans[0].id], false));
    expect(result.current.preview).toBeNull();
    await waitFor(() => expect(render).toHaveBeenCalledTimes(2));
    await act(async () =>
      latest.resolve({
        ...preview,
        masked_text: 'Alice',
        replaced_occurrences: 0,
        retained_occurrences: 1,
      }),
    );
    await waitFor(() => expect(result.current.preview?.masked_text).toBe('Alice'));
    await act(async () => stale.resolve(preview));
    expect(result.current.preview?.masked_text).toBe('Alice');
    act(() => result.current.changeText('', true));
    expect(result.current.analysis).toBeNull();
    expect(result.current.selected.size).toBe(0);
  });
  it('keeps text on failure and does not claim clipboard success', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: vi.fn().mockRejectedValue(new Error('denied')) },
    });
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => {
      await result.current.analyze();
    });
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    await act(async () => {
      await result.current.copy();
    });
    expect(result.current.copyStatus).toContain('clipboard is not available');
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
    await act(async () => {
      await result.current.analyze();
    });
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    await act(async () => {
      await result.current.copy();
    });
    expect(writeText).toHaveBeenCalledWith(output.masked_text);
    expect(result.current.copyStatus).toBe('Masked text copied.');
  });
  it('keeps manual spans, removals and deselections when the sensitivity changes', async () => {
    const text = 'Meet Ms. Kim, email kim@x.co';
    const auto: Analysis = {
      ...analysis,
      spans: [
        {
          id: 'b'.repeat(20),
          start: 8,
          end: 11,
          label: 'PERSON',
          group_id: 'g1',
          placeholder: '[PERSON_1]',
          detectors: ['postprocess:field-cue'],
          confidence: null,
        },
        {
          id: 'c'.repeat(20),
          start: 19,
          end: 27,
          label: 'EMAIL',
          group_id: 'g2',
          placeholder: '[EMAIL_1]',
          detectors: ['ner:self-trained'],
          confidence: null,
        },
      ],
    };
    vi.spyOn(api, 'analyze').mockResolvedValue(auto);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    const annotate = vi.spyOn(api, 'annotate').mockImplementation(async (_t, hash, drafts) => ({
      document_hash: hash,
      spans: drafts.map((d, i) => ({
        id: String(i).repeat(20),
        start: d.start,
        end: d.end,
        label: d.label,
        group_id: `g${i}`,
        placeholder: `[${d.label}_1]`,
        detectors: d.detectors,
        confidence: null,
      })),
    }));
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText(text));
    await act(async () => {
      await result.current.analyze();
    });
    act(() => result.current.updateSelection(['c'.repeat(20)], false)); // keep the email
    await act(async () => {
      await result.current.addSpan(0, 3, 'PERSON');
    }); // mark three characters by hand
    await act(async () => {
      result.current.setSensitivity('recall');
    });
    await waitFor(() => expect(result.current.analysis?.sensitivity ?? 'x').toBeTruthy());
    await waitFor(() => expect(annotate).toHaveBeenCalledTimes(2));
    const spans = result.current.analysis!.spans;
    expect(spans.map((e) => [e.start, e.end, e.label])).toEqual([
      [0, 3, 'PERSON'],
      [8, 11, 'PERSON'],
      [19, 27, 'EMAIL'],
    ]);
    const email = spans.find((e) => e.label === 'EMAIL')!;
    expect(result.current.selected.has(email.id)).toBe(false);
    expect(result.current.sensitivity).toBe('recall');
  });
  it('extracts an uploaded file, waits for review and clears everything on a new session', async () => {
    const extracted = {
      kind: 'docx' as const,
      text: 'Name: Anna',
      characters: 10,
      pages: 0,
      segments: [{ start: 0, end: 10, kind: 'paragraph' as const, label: 'Paragraph 1' }],
      warnings: [],
    };
    vi.spyOn(api, 'extract').mockResolvedValue(extracted);
    const { result } = renderHook(useWorkspace);
    await act(async () => {
      await result.current.loadFile(new File(['x'], 'contract.docx'));
    });
    expect(result.current.stage).toBe('checking');
    expect(result.current.text).toBe('Name: Anna');
    expect(result.current.downloadName).toBe('contract-masked.txt');
    act(() => result.current.changeText('', true));
    expect(result.current.stage).toBe('empty');
    expect(result.current.source.kind).toBe('paste');
  });
  it('rejects files over 10 MB before uploading', async () => {
    const extract = vi.spyOn(api, 'extract');
    const { result } = renderHook(useWorkspace);
    const big = new File(['x'], 'big.pdf');
    Object.defineProperty(big, 'size', { value: 11 * 1024 * 1024 });
    await act(async () => {
      await result.current.loadFile(big);
    });
    expect(extract).not.toHaveBeenCalled();
    expect(result.current.error).toContain('10 MB');
  });
  it('keeps the active document, decisions and preview when a replacement upload fails', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    vi.spyOn(api, 'extract').mockRejectedValue(new Error('bad file'));
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => {
      await result.current.analyze();
    });
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    act(() => result.current.updateSelection([analysis.spans[0].id], false));
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    await act(async () => {
      await result.current.loadFile(new File(['x'], 'broken.pdf'));
    });
    expect(result.current.text).toBe('Alice');
    expect(result.current.analysis).toEqual({
      ...analysis,
      input: 'Alice',
      sensitivity: 'balanced',
    });
    expect(result.current.selected.size).toBe(0);
    expect(result.current.preview).not.toBeNull();
    expect(result.current.canUndo).toBe(true);
    expect(result.current.error).not.toBe('');
  });
  it('cancels only the pending replacement and discards its late response', async () => {
    const pending = deferred<{
      kind: 'txt';
      text: string;
      characters: number;
      pages: number;
      segments: [];
      warnings: [];
    }>();
    vi.spyOn(api, 'extract').mockReturnValue(pending.promise);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Keep this text'));
    let job!: Promise<void>;
    act(() => {
      job = result.current.loadFile(new File(['new'], 'new.txt'));
    });
    expect(result.current.pendingFileName).toBe('new.txt');
    act(() => result.current.cancel());
    await act(async () => {
      pending.resolve({
        kind: 'txt',
        text: 'Late replacement',
        characters: 16,
        pages: 0,
        segments: [],
        warnings: [],
      });
      await job;
    });
    expect(result.current.text).toBe('Keep this text');
    expect(result.current.extracting).toBe(false);
    expect(result.current.source.kind).toBe('paste');
  });
  it('only installs the latest replacement when extraction completes out of order', async () => {
    const first = deferred<Extracted>();
    const second = deferred<Extracted>();
    vi.spyOn(api, 'extract').mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    const { result } = renderHook(useWorkspace);
    let a!: Promise<void>;
    let b!: Promise<void>;
    act(() => {
      a = result.current.loadFile(new File(['a'], 'a.txt'));
    });
    act(() => {
      b = result.current.loadFile(new File(['b'], 'b.txt'));
    });
    const extracted: Extracted = {
      kind: 'txt',
      text: 'Second',
      characters: 6,
      pages: 0,
      segments: [],
      warnings: [],
    };
    await act(async () => {
      second.resolve(extracted);
      await b;
    });
    await act(async () => {
      first.resolve({ ...extracted, text: 'First' });
      await a;
    });
    expect(result.current.text).toBe('Second');
    expect(result.current.source.kind === 'file' && result.current.source.name).toBe('b.txt');
  });
  it('undo restores selection, clears stale preview and is forgotten when the document changes', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => {
      await result.current.analyze();
    });
    act(() => result.current.updateSelection([analysis.spans[0].id], false));
    expect(result.current.selected.size).toBe(0);
    expect(result.current.canUndo).toBe(true);
    act(() => result.current.undo());
    expect(result.current.selected.has(analysis.spans[0].id)).toBe(true);
    expect(result.current.preview).toBeNull();
    expect(result.current.canUndo).toBe(false);
    act(() => result.current.changeText('Bob'));
    expect(result.current.canUndo).toBe(false);
    expect(result.current.hasReviewChanges).toBe(false);
  });
  it('style changes invalidate preview synchronously and preview errors can be retried', async () => {
    vi.spyOn(api, 'analyze').mockResolvedValue(analysis);
    const render = vi
      .spyOn(api, 'render')
      .mockResolvedValueOnce(preview)
      .mockRejectedValueOnce(new Error('render failed'))
      .mockResolvedValue(preview);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => {
      await result.current.analyze();
    });
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    act(() => result.current.setStyle('partial'));
    expect(result.current.preview).toBeNull();
    await waitFor(() => expect(result.current.renderError).not.toBe(''));
    expect(result.current.preview).toBeNull();
    act(() => result.current.retryPreview());
    await waitFor(() => expect(result.current.preview).not.toBeNull());
    expect(result.current.renderError).toBe('');
    expect(render).toHaveBeenCalledTimes(3);
  });
  it('keeps review decisions and the previous sensitivity when a re-analysis is cancelled', async () => {
    const pending = deferred<Analysis>();
    vi.spyOn(api, 'analyze').mockResolvedValueOnce(analysis).mockReturnValueOnce(pending.promise);
    vi.spyOn(api, 'render').mockResolvedValue(preview);
    const { result } = renderHook(useWorkspace);
    act(() => result.current.changeText('Alice'));
    await act(async () => {
      await result.current.analyze();
    });
    act(() => result.current.updateSelection([analysis.spans[0].id], false));
    act(() => result.current.setSensitivity('recall'));
    expect(result.current.analyzing).toBe(true);
    expect(result.current.analysis).not.toBeNull();
    act(() => result.current.cancel());
    await act(async () => pending.resolve({ ...analysis, spans: [] }));
    expect(result.current.analysis?.spans.length).toBe(1);
    expect(result.current.selected.size).toBe(0);
    expect(result.current.sensitivity).toBe('balanced');
    expect(result.current.canUndo).toBe(true);
  });
});
