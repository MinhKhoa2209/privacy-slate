import { useCallback, useEffect, useRef, useState } from 'react';
import { api, errorMessage, type Draft } from '../lib/api';
import type { Analysis, Entity, Extracted, Label, MaskStyle, Preview, Sensitivity } from '../lib/types';
import { codePointCount } from '../lib/offsets';

export const MAX_CHARACTERS = 200_000;
export const MAX_UPLOAD = 10 * 1024 * 1024;
type DocumentAnalysis = Analysis & { input: string };
export type Source = { kind: 'paste' } | { kind: 'file'; name: string; size: number; extracted: Extracted; file: File };
export type Stage = 'empty' | 'editing' | 'extracting' | 'checking' | 'analyzing' | 'reviewing';
const key = (e: { start: number; end: number; label: string }) => `${e.start}:${e.end}:${e.label}`;
const overlaps = (a: { start: number; end: number }, b: { start: number; end: number }) => a.start < b.end && b.start < a.end;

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
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [copyStatus, setCopyStatus] = useState('');
  const [sensitivity, setSensitivityState] = useState<Sensitivity>('balanced');
  const [style, setStyle] = useState<MaskStyle>('placeholder');
  const [activeId, setActiveId] = useState<string | null>(null);
  // Review decisions survive a re-analysis with another sensitivity: manual spans, removed spans, deselections.
  const manual = useRef<Draft[]>([]);
  const removed = useRef<Set<string>>(new Set());
  const excluded = useRef<Set<string>>(new Set());
  const generation = useRef(0);
  const renderGeneration = useRef(0);
  const controllers = useRef<{ analyze?: AbortController; render?: AbortController; extract?: AbortController }>({});

  useEffect(() => () => Object.values(controllers.current).forEach(c => c?.abort()), []);

  const invalidate = useCallback(() => {
    generation.current++; renderGeneration.current++;
    Object.values(controllers.current).forEach(c => c?.abort());
    setAnalysis(null); setSelected(new Set()); setPreview(null); setActiveId(null);
    setAnalyzing(false); setRendering(false); setExtracting(false); setEditing(false); setError(''); setCopyStatus('');
  }, []);

  const forgetReview = () => { manual.current = []; removed.current = new Set(); excluded.current = new Set(); };

  const changeText = useCallback((value: string, reset = false) => {
    invalidate(); forgetReview();
    setText(value); setChecking(false);
    if (reset) setSource({ kind: 'paste' });
    setNotice(reset ? 'Đã xóa tài liệu và kết quả khỏi phiên này.' : '');
  }, [invalidate]);

  const loadFile = useCallback(async (file: File) => {
    invalidate(); forgetReview();
    setNotice(''); setChecking(false);
    if (file.size > MAX_UPLOAD) { setError('Tệp lớn hơn 10 MB.'); return; }
    const job = generation.current;
    const controller = new AbortController(); controllers.current.extract = controller;
    setExtracting(true); setText(''); setSource({ kind: 'paste' });
    try {
      const extracted = await api.extract(file, controller.signal);
      if (job !== generation.current) return;
      setText(extracted.text); setSource({ kind: 'file', name: file.name, size: file.size, extracted, file }); setChecking(true);
    } catch (err) {
      if (job === generation.current && !controller.signal.aborted) setError(errorMessage(err));
    } finally { if (job === generation.current) setExtracting(false); }
  }, [invalidate]);

  const cancel = useCallback(() => {
    const wasExtracting = extracting;
    invalidate();
    setNotice(wasExtracting ? 'Đã hủy đọc tệp.' : 'Đã hủy phân tích.');
    if (wasExtracting) { setText(''); setSource({ kind: 'paste' }); }
  }, [extracting, invalidate]);

  const merge = useCallback(async (input: string, result: Analysis, signal: AbortSignal): Promise<Analysis> => {
    const auto = result.spans.filter(e => !removed.current.has(key(e)));
    const extra = manual.current.filter(m => !auto.some(e => overlaps(e, m)));
    if (auto.length === result.spans.length && !extra.length) return result;
    const drafts: Draft[] = [...auto.map(({ start, end, label, detectors }) => ({ start, end, label, detectors })), ...extra].sort((a, b) => a.start - b.start);
    const annotated = await api.annotate(input, result.document_hash, drafts, signal);
    return { ...result, spans: annotated.spans };
  }, []);

  const analyze = useCallback(async (mode?: Sensitivity) => {
    const level = mode ?? sensitivity;
    if (!text.trim() || codePointCount(text) > MAX_CHARACTERS) return;
    const job = ++generation.current;
    renderGeneration.current++;
    controllers.current.analyze?.abort(); controllers.current.render?.abort();
    const controller = new AbortController(); controllers.current.analyze = controller;
    setAnalyzing(true); setChecking(false); setRendering(false); setAnalysis(null); setSelected(new Set()); setPreview(null);
    setError(''); setNotice(''); setCopyStatus(''); setActiveId(null);
    try {
      const input = text;
      const result = await merge(input, await api.analyze(input, level, controller.signal), controller.signal);
      if (job !== generation.current) return;
      setAnalysis({ ...result, input });
      setSelected(new Set(result.spans.filter(e => !excluded.current.has(key(e))).map(e => e.id)));
      setActiveId(result.spans[0]?.id ?? null);
      setNotice(result.spans.length ? `Tìm thấy ${result.spans.length} vùng. Hãy rà soát trước khi xuất.` : 'Không thấy loại thông tin được hỗ trợ. Hãy tự đọc lại trước khi chia sẻ.');
    } catch (err) {
      if (job === generation.current && !controller.signal.aborted) setError(errorMessage(err));
    } finally { if (job === generation.current) setAnalyzing(false); }
  }, [text, sensitivity, merge]);

  const setSensitivity = useCallback((value: Sensitivity) => {
    setSensitivityState(value);
    if (analysis && analysis.input === text) void analyze(value);
  }, [analysis, analyze, text]);

  const editSpans = useCallback(async (next: Draft[], message: string) => {
    if (!analysis || analysis.input !== text) return;
    const job = generation.current;
    setEditing(true); setError('');
    try {
      const result = await api.annotate(text, analysis.document_hash, next);
      if (job !== generation.current) return;
      renderGeneration.current++;
      setAnalysis({ ...analysis, spans: result.spans });
      setSelected(new Set(result.spans.filter(e => !excluded.current.has(key(e))).map(e => e.id)));
      setNotice(message);
    } catch (err) {
      if (job === generation.current) setError(errorMessage(err));
    } finally { if (job === generation.current) setEditing(false); }
  }, [analysis, text]);

  const drafts = useCallback((spans: Entity[]) => spans.map(({ start, end, label, detectors }) => ({ start, end, label, detectors })), []);
  const addSpan = useCallback(async (start: number, end: number, label: Label) => {
    if (!analysis) return;
    const draft = { start, end, label, detectors: ['manual'] };
    manual.current = [...manual.current.filter(m => !overlaps(m, draft)), draft];
    excluded.current.delete(key(draft)); removed.current.delete(key(draft));
    await editSpans([...drafts(analysis.spans), draft].sort((a, b) => a.start - b.start), 'Đã thêm vùng bạn đánh dấu.');
  }, [analysis, drafts, editSpans]);
  const removeSpans = useCallback(async (ids: string[]) => {
    if (!analysis) return;
    const gone = analysis.spans.filter(e => ids.includes(e.id));
    gone.forEach(e => { removed.current.add(key(e)); });
    manual.current = manual.current.filter(m => !gone.some(e => key(e) === key(m)));
    await editSpans(drafts(analysis.spans.filter(e => !ids.includes(e.id))), 'Đã xóa vùng khỏi danh sách.');
  }, [analysis, drafts, editSpans]);

  const updateSelection = useCallback((ids: string[], checked: boolean) => {
    if (!analysis) return;
    renderGeneration.current++;
    controllers.current.render?.abort();
    setPreview(null); setRendering(true); setCopyStatus(''); setError('');
    for (const e of analysis.spans.filter(s => ids.includes(s.id))) {
      if (checked) excluded.current.delete(key(e)); else excluded.current.add(key(e));
    }
    setSelected(previous => {
      const next = new Set(previous);
      for (const id of ids) { if (checked) next.add(id); else next.delete(id); }
      return next;
    });
  }, [analysis]);

  useEffect(() => {
    if (!analysis || analysis.input !== text) return;
    const job = ++renderGeneration.current;
    const controller = new AbortController(); controllers.current.render = controller;
    setRendering(true); setPreview(null);
    api.render(text, analysis, selected, controller.signal, style).then(result => {
      if (!controller.signal.aborted && job === renderGeneration.current) {
        if (result.document_hash !== analysis.document_hash) throw new Error('Document mismatch');
        setPreview(result); setError('');
      }
    }).catch(err => {
      if (!controller.signal.aborted && job === renderGeneration.current) setError(errorMessage(err));
    }).finally(() => { if (!controller.signal.aborted && job === renderGeneration.current) setRendering(false); });
    return () => controller.abort();
  }, [analysis, selected, text, style]);

  const copy = async () => {
    if (!preview || rendering) return;
    const job = generation.current; const renderJob = renderGeneration.current;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(preview.masked_text);
      if (job === generation.current && renderJob === renderGeneration.current) setCopyStatus('Đã sao chép bản đã che.');
    } catch {
      if (job === generation.current && renderJob === renderGeneration.current) setCopyStatus('Không truy cập được clipboard. Hãy mở “Bản đã che”, chọn toàn bộ và sao chép thủ công.');
    }
  };
  const downloadName = source.kind === 'file' ? `${source.name.replace(/\.[^.]+$/, '')}-da-che.txt` : 'van-ban-da-che.txt';
  const download = () => {
    if (!preview || rendering) return;
    const url = URL.createObjectURL(new Blob([preview.masked_text], { type: 'text/plain;charset=utf-8' }));
    const link = document.createElement('a'); link.href = url; link.download = downloadName; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const [exporting, setExporting] = useState(false);
  const original = source.kind === 'file' ? source : null;
  const exportKind = original && original.extracted.kind !== 'txt' && !original.extracted.warnings.includes('OCR_USED') && text === original.extracted.text ? original.extracted.kind : null;
  const exportName = original ? `${original.name.replace(/\.[^.]+$/, '')}-da-che.${original.extracted.kind}` : '';
  const exportOriginal = async () => {
    if (!original || !exportKind || !analysis || rendering || exporting || !selected.size) return;
    const job = generation.current;
    setExporting(true); setCopyStatus('');
    try {
      const blob = await api.exportFile(original.file, text, analysis, selected, style);
      if (job !== generation.current) return;
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a'); link.href = url; link.download = exportName; link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setCopyStatus(exportKind === 'pdf' ? 'Đã tải PDF đã che (dạng ảnh, không còn lớp chữ).' : 'Đã tải DOCX đã che. Hãy mở lại để kiểm tra trước khi chia sẻ.');
    } catch (err) {
      if (job === generation.current) setError(errorMessage(err));
    } finally { if (job === generation.current) setExporting(false); }
  };

  const stage: Stage = extracting ? 'extracting' : analyzing ? 'analyzing' : checking ? 'checking' : analysis ? 'reviewing' : text ? 'editing' : 'empty';
  return { text, source, stage, analysis, selected, preview, analyzing, rendering, editing, extracting, error, notice, copyStatus,
    sensitivity, setSensitivity, style, setStyle, activeId, setActiveId, downloadName, exportKind, exportName, exporting, exportOriginal,
    changeText, loadFile, cancel, analyze, updateSelection, addSpan, removeSpans, copy, download };
}
export type WorkspaceState = ReturnType<typeof useWorkspace>;
