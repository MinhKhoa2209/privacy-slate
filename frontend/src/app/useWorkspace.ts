import { useCallback, useEffect, useRef, useState } from 'react';
import { api, errorMessage, type Draft } from '../lib/api';
import type {
  Analysis,
  Entity,
  Extracted,
  Label,
  MaskStyle,
  Preview,
  Sensitivity,
} from '../lib/types';
import { codePointCount } from '../lib/offsets';

export const MAX_CHARACTERS = 200_000;
export const MAX_UPLOAD = 10 * 1024 * 1024;
type DocumentAnalysis = Analysis & { input: string };
export type Source =
  | { kind: 'paste' }
  | { kind: 'file'; name: string; size: number; extracted: Extracted; file: File };
export type Stage = 'empty' | 'editing' | 'extracting' | 'checking' | 'analyzing' | 'reviewing';
const key = (e: { start: number; end: number; label: string }) => `${e.start}:${e.end}:${e.label}`;
const overlaps = (a: { start: number; end: number }, b: { start: number; end: number }) =>
  a.start < b.end && b.start < a.end;
type ReviewSnapshot = {
  analysis: DocumentAnalysis;
  selected: Set<string>;
  manual: Draft[];
  removed: Set<string>;
  excluded: Set<string>;
  activeId: string | null;
};

export function useWorkspace() {
  const [text, setText] = useState('');
  const [source, setSource] = useState<Source>({ kind: 'paste' });
  const [extracting, setExtracting] = useState(false);
  const [checking, setChecking] = useState(false);
  const [analysis, setAnalysis] = useState<DocumentAnalysis | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [preview, setPreview] = useState<Preview | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [rendering, setRendering] = useState(false);
  const [editing, setEditing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [copyStatus, setCopyStatus] = useState('');
  const [sensitivity, setSensitivityState] = useState<Sensitivity>('balanced');
  const [style, setStyle] = useState<MaskStyle>('placeholder');
  const [activeId, setActiveId] = useState<string | null>(null);
  const [pendingFileName, setPendingFileName] = useState('');
  const [history, setHistory] = useState<ReviewSnapshot[]>([]);
  const [renderRevision, setRenderRevision] = useState(0);
  const [renderError, setRenderError] = useState('');
  // Review decisions survive a re-analysis with another sensitivity: manual spans, removed spans, deselections.
  const manual = useRef<Draft[]>([]);
  const removed = useRef<Set<string>>(new Set());
  const excluded = useRef<Set<string>>(new Set());
  const generation = useRef(0);
  const renderGeneration = useRef(0);
  const extractionGeneration = useRef(0);
  const controllers = useRef<{
    analyze?: AbortController;
    render?: AbortController;
    extract?: AbortController;
  }>({});

  useEffect(() => () => Object.values(controllers.current).forEach((c) => c?.abort()), []);

  const invalidate = useCallback(() => {
    generation.current++;
    renderGeneration.current++;
    extractionGeneration.current++;
    Object.values(controllers.current).forEach((c) => c?.abort());
    setAnalysis(null);
    setSelected(new Set());
    setPreview(null);
    setActiveId(null);
    setAnalyzing(false);
    setRendering(false);
    setExtracting(false);
    setEditing(false);
    setExporting(false);
    setError('');
    setCopyStatus('');
    setPendingFileName('');
    setHistory([]);
    setRenderError('');
  }, []);

  const forgetReview = () => {
    manual.current = [];
    removed.current = new Set();
    excluded.current = new Set();
  };

  const changeText = useCallback(
    (value: string, reset = false) => {
      invalidate();
      forgetReview();
      setText(value);
      setChecking(false);
      if (reset) setSource({ kind: 'paste' });
      setNotice(reset && !value ? 'The document and results were cleared from this session.' : '');
    },
    [invalidate],
  );

  const loadFile = useCallback(
    async (file: File) => {
      if (file.size > MAX_UPLOAD) {
        setError('The file is larger than 10 MB.');
        return;
      }
      const job = ++extractionGeneration.current;
      controllers.current.extract?.abort();
      const controller = new AbortController();
      controllers.current.extract = controller;
      setExtracting(true);
      setPendingFileName(file.name);
      setError('');
      setCopyStatus('');
      try {
        const extracted = await api.extract(file, controller.signal);
        if (job !== extractionGeneration.current || controller.signal.aborted) return;
        invalidate();
        forgetReview();
        setNotice('');
        setText(extracted.text);
        setSource({ kind: 'file', name: file.name, size: file.size, extracted, file });
        setChecking(true);
      } catch (err) {
        if (job === extractionGeneration.current && !controller.signal.aborted)
          setError(errorMessage(err));
      } finally {
        if (job === extractionGeneration.current) {
          setExtracting(false);
          setPendingFileName('');
        }
      }
    },
    [invalidate],
  );

  const cancel = useCallback(() => {
    if (extracting) {
      extractionGeneration.current++;
      controllers.current.extract?.abort();
      setExtracting(false);
      setPendingFileName('');
      setError('');
      setNotice('File reading was cancelled. Your current document is unchanged.');
      return;
    }
    if (analyzing && analysis?.input === text) {
      generation.current++;
      renderGeneration.current++;
      controllers.current.analyze?.abort();
      controllers.current.render?.abort();
      setAnalyzing(false);
      setSensitivityState(analysis.sensitivity ?? 'balanced');
      setRenderRevision((v) => v + 1);
      setNotice('The new search was cancelled. Your review decisions are unchanged.');
      return;
    }
    invalidate();
    setChecking(source.kind === 'file');
    setNotice('The search was cancelled.');
  }, [extracting, analyzing, analysis, text, invalidate, source]);

  const beginEdit = useCallback(() => {
    invalidate();
    forgetReview();
    setChecking(false);
    setNotice('You are editing the text. Search it again when you are done.');
  }, [invalidate]);

  const saveUndo = useCallback(() => {
    if (!analysis) return;
    setHistory((previous) => [
      ...previous.slice(-19),
      {
        analysis,
        selected: new Set(selected),
        manual: [...manual.current],
        removed: new Set(removed.current),
        excluded: new Set(excluded.current),
        activeId,
      },
    ]);
  }, [analysis, selected, activeId]);

  const undo = useCallback(() => {
    const snapshot = history.at(-1);
    if (!snapshot || editing || analyzing || extracting) return;
    renderGeneration.current++;
    controllers.current.render?.abort();
    setPreview(null);
    setRendering(true);
    manual.current = snapshot.manual;
    removed.current = snapshot.removed;
    excluded.current = snapshot.excluded;
    setAnalysis(snapshot.analysis);
    setSelected(new Set(snapshot.selected));
    setActiveId(snapshot.activeId);
    setHistory((previous) => previous.slice(0, -1));
    setError('');
    setRenderError('');
    setCopyStatus('');
    setNotice('The last review change was undone.');
  }, [history, editing, analyzing, extracting]);

  const merge = useCallback(
    async (input: string, result: Analysis, signal: AbortSignal): Promise<Analysis> => {
      const auto = result.spans.filter((e) => !removed.current.has(key(e)));
      const extra = manual.current.filter((m) => !auto.some((e) => overlaps(e, m)));
      if (auto.length === result.spans.length && !extra.length) return result;
      const drafts: Draft[] = [
        ...auto.map(({ start, end, label, detectors }) => ({ start, end, label, detectors })),
        ...extra,
      ].sort((a, b) => a.start - b.start);
      const annotated = await api.annotate(input, result.document_hash, drafts, signal);
      return { ...result, spans: annotated.spans };
    },
    [],
  );

  const analyze = useCallback(
    async (mode?: Sensitivity) => {
      const level = mode ?? sensitivity;
      if (!text.trim() || codePointCount(text) > MAX_CHARACTERS || extracting || editing) return;
      const job = ++generation.current;
      renderGeneration.current++;
      controllers.current.analyze?.abort();
      controllers.current.render?.abort();
      const controller = new AbortController();
      controllers.current.analyze = controller;
      const previous = analysis?.input === text ? analysis : null;
      setAnalyzing(true);
      setChecking(false);
      setRendering(false);
      setPreview(null);
      if (!previous) {
        setAnalysis(null);
        setSelected(new Set());
        setActiveId(null);
      }
      setError('');
      setNotice('');
      setCopyStatus('');
      setRenderError('');
      try {
        const input = text;
        const result = await merge(
          input,
          await api.analyze(input, level, controller.signal),
          controller.signal,
        );
        if (job !== generation.current) return;
        setAnalysis({ ...result, sensitivity: level, input });
        setHistory([]);
        setSelected(
          new Set(result.spans.filter((e) => !excluded.current.has(key(e))).map((e) => e.id)),
        );
        setActiveId(result.spans[0]?.id ?? null);
        setNotice(
          result.spans.length
            ? `Found ${result.spans.length} ${result.spans.length === 1 ? 'item' : 'items'}. Review them before you export.`
            : 'No supported type of information was found. Read the text yourself before you share it.',
        );
      } catch (err) {
        if (job === generation.current && !controller.signal.aborted) {
          setError(errorMessage(err));
          if (previous) {
            setSensitivityState(previous.sensitivity ?? sensitivity);
            setRenderRevision((v) => v + 1);
          }
        }
      } finally {
        if (job === generation.current) setAnalyzing(false);
      }
    },
    [text, sensitivity, merge, extracting, editing, analysis],
  );

  const setSensitivity = useCallback(
    (value: Sensitivity) => {
      setSensitivityState(value);
      if (analysis && analysis.input === text) void analyze(value);
    },
    [analysis, analyze, text],
  );

  const editSpans = useCallback(
    async (next: Draft[], message: string) => {
      if (!analysis || analysis.input !== text) return false;
      const job = generation.current;
      setEditing(true);
      setError('');
      setPreview(null);
      setCopyStatus('');
      try {
        const result = await api.annotate(text, analysis.document_hash, next);
        if (job !== generation.current) return false;
        renderGeneration.current++;
        setAnalysis({ ...analysis, spans: result.spans });
        setSelected(
          new Set(result.spans.filter((e) => !excluded.current.has(key(e))).map((e) => e.id)),
        );
        setNotice(message);
        return true;
      } catch (err) {
        if (job === generation.current) setError(errorMessage(err));
        if (job === generation.current) setRenderRevision((v) => v + 1);
        return false;
      } finally {
        if (job === generation.current) setEditing(false);
      }
    },
    [analysis, text],
  );

  const drafts = useCallback(
    (spans: Entity[]) =>
      spans.map(({ start, end, label, detectors }) => ({ start, end, label, detectors })),
    [],
  );
  const addSpan = useCallback(
    async (start: number, end: number, label: Label) => {
      if (!analysis || editing || extracting) return false;
      const job = generation.current;
      const previous = manual.current;
      const oldExcluded = new Set(excluded.current);
      const oldRemoved = new Set(removed.current);
      saveUndo();
      const draft = { start, end, label, detectors: ['manual'] };
      manual.current = [...manual.current.filter((m) => !overlaps(m, draft)), draft];
      excluded.current.delete(key(draft));
      removed.current.delete(key(draft));
      const success = await editSpans(
        [...drafts(analysis.spans), draft].sort((a, b) => a.start - b.start),
        'Your marked item was added.',
      );
      if (!success && job === generation.current) {
        manual.current = previous;
        excluded.current = oldExcluded;
        removed.current = oldRemoved;
        setHistory((h) => h.slice(0, -1));
      }
      return success;
    },
    [analysis, drafts, editSpans, editing, extracting, saveUndo],
  );
  const removeSpans = useCallback(
    async (ids: string[]) => {
      if (!analysis || editing || extracting) return;
      const job = generation.current;
      saveUndo();
      const oldRemoved = new Set(removed.current);
      const oldManual = manual.current;
      const gone = analysis.spans.filter((e) => ids.includes(e.id));
      gone.forEach((e) => {
        removed.current.add(key(e));
      });
      manual.current = manual.current.filter((m) => !gone.some((e) => key(e) === key(m)));
      const success = await editSpans(
        drafts(analysis.spans.filter((e) => !ids.includes(e.id))),
        'The item was removed.',
      );
      if (!success && job === generation.current) {
        removed.current = oldRemoved;
        manual.current = oldManual;
        setHistory((h) => h.slice(0, -1));
      }
    },
    [analysis, drafts, editSpans, editing, extracting, saveUndo],
  );

  const updateSelection = useCallback(
    (ids: string[], checked: boolean) => {
      if (!analysis || editing || extracting) return;
      if (!analysis.spans.some((e) => ids.includes(e.id) && selected.has(e.id) !== checked)) return;
      saveUndo();
      renderGeneration.current++;
      controllers.current.render?.abort();
      setPreview(null);
      setRendering(true);
      setCopyStatus('');
      setError('');
      for (const e of analysis.spans.filter((s) => ids.includes(s.id))) {
        if (checked) excluded.current.delete(key(e));
        else excluded.current.add(key(e));
      }
      setSelected((previous) => {
        const next = new Set(previous);
        for (const id of ids) {
          if (checked) next.add(id);
          else next.delete(id);
        }
        return next;
      });
    },
    [analysis, editing, extracting, selected, saveUndo],
  );

  const changeStyle = useCallback(
    (value: MaskStyle) => {
      if (value === style) return;
      renderGeneration.current++;
      controllers.current.render?.abort();
      setPreview(null);
      setRendering(true);
      setRenderError('');
      setCopyStatus('');
      setStyle(value);
    },
    [style],
  );

  useEffect(() => {
    if (!analysis || analysis.input !== text) return;
    const job = ++renderGeneration.current;
    const controller = new AbortController();
    controllers.current.render = controller;
    setRendering(true);
    setPreview(null);
    setRenderError('');
    api
      .render(text, analysis, selected, controller.signal, style)
      .then((result) => {
        if (!controller.signal.aborted && job === renderGeneration.current) {
          if (result.document_hash !== analysis.document_hash) throw new Error('Document mismatch');
          setPreview(result);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted && job === renderGeneration.current)
          setRenderError(errorMessage(err));
      })
      .finally(() => {
        if (!controller.signal.aborted && job === renderGeneration.current) setRendering(false);
      });
    return () => controller.abort();
  }, [analysis, selected, text, style, renderRevision]);

  const copy = async () => {
    if (!preview || rendering || editing || extracting) return;
    const job = generation.current;
    const renderJob = renderGeneration.current;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(preview.masked_text);
      if (job === generation.current && renderJob === renderGeneration.current)
        setCopyStatus('Masked text copied.');
    } catch {
      if (job === generation.current && renderJob === renderGeneration.current)
        setCopyStatus(
          'The clipboard is not available. Open the Masked tab, select all the text and copy it by hand.',
        );
    }
  };
  const downloadName =
    source.kind === 'file'
      ? `${source.name.replace(/\.[^.]+$/, '')}-masked.txt`
      : 'text-masked.txt';
  const download = () => {
    if (!preview || rendering || editing || extracting) return;
    const url = URL.createObjectURL(
      new Blob([preview.masked_text], { type: 'text/plain;charset=utf-8' }),
    );
    const link = document.createElement('a');
    link.href = url;
    link.download = downloadName;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const original = source.kind === 'file' ? source : null;
  const exportKind =
    original &&
    original.extracted.kind !== 'txt' &&
    !original.extracted.warnings.includes('OCR_USED') &&
    text === original.extracted.text
      ? original.extracted.kind
      : null;
  const exportName = original
    ? `${original.name.replace(/\.[^.]+$/, '')}-masked.${original.extracted.kind}`
    : '';
  const exportOriginal = async () => {
    if (
      !original ||
      !exportKind ||
      !analysis ||
      !preview ||
      rendering ||
      editing ||
      extracting ||
      exporting ||
      !selected.size
    )
      return;
    const job = generation.current;
    const renderJob = renderGeneration.current;
    setExporting(true);
    setCopyStatus('');
    try {
      const blob = await api.exportFile(original.file, text, analysis, selected, style);
      if (job !== generation.current || renderJob !== renderGeneration.current) return;
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = exportName;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setCopyStatus(
        exportKind === 'pdf'
          ? 'Masked PDF downloaded (image only, no searchable text).'
          : 'Masked DOCX downloaded. Open it and check it before you share it.',
      );
    } catch (err) {
      if (job === generation.current && renderJob === renderGeneration.current)
        setError(errorMessage(err));
    } finally {
      if (job === generation.current) setExporting(false);
    }
  };

  const stage: Stage = extracting
    ? 'extracting'
    : analyzing
      ? 'analyzing'
      : checking
        ? 'checking'
        : analysis
          ? 'reviewing'
          : text
            ? 'editing'
            : 'empty';
  return {
    text,
    source,
    stage,
    analysis,
    selected,
    preview,
    analyzing,
    rendering,
    editing,
    extracting,
    error,
    notice,
    copyStatus,
    pendingFileName,
    renderError,
    sensitivity,
    setSensitivity,
    style,
    setStyle: changeStyle,
    activeId,
    setActiveId,
    downloadName,
    exportKind,
    exportName,
    exporting,
    exportOriginal,
    beginEdit,
    undo,
    canUndo: history.length > 0,
    hasReviewChanges:
      manual.current.length > 0 || removed.current.size > 0 || excluded.current.size > 0,
    retryPreview: () => setRenderRevision((v) => v + 1),
    changeText,
    loadFile,
    cancel,
    analyze,
    updateSelection,
    addSpan,
    removeSpans,
    copy,
    download,
  };
}
export type WorkspaceState = ReturnType<typeof useWorkspace>;
