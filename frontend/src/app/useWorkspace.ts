import { useCallback, useEffect, useRef, useState } from 'react';
import { api, errorMessage } from '../lib/api';
import type { Analysis, Entity, Label, MaskStyle, Preview, Sensitivity } from '../lib/types';
import { codePointCount } from '../lib/offsets';

type DocumentAnalysis = Analysis & { input: string };
export function useWorkspace() {
  const [text, setText] = useState('');
  const [analysis, setAnalysis] = useState<DocumentAnalysis | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [preview, setPreview] = useState<Preview | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [rendering, setRendering] = useState(false);
  const [view, setView] = useState<'edit' | 'highlight'>('edit');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [copyStatus, setCopyStatus] = useState('');
  const [sensitivity, setSensitivityState] = useState<Sensitivity>('balanced');
  const [style, setStyle] = useState<MaskStyle>('placeholder');
  const [editing, setEditing] = useState(false);
  const generation = useRef(0);
  const renderGeneration = useRef(0);
  const analyzeController = useRef<AbortController | null>(null);
  const renderController = useRef<AbortController | null>(null);

  useEffect(() => () => { analyzeController.current?.abort(); renderController.current?.abort(); }, []);

  const changeText = useCallback((value: string, reset = false) => {
    generation.current++;
    renderGeneration.current++;
    analyzeController.current?.abort();
    renderController.current?.abort();
    setText(value); setAnalysis(null); setSelected(new Set()); setPreview(null);
    setAnalyzing(false); setRendering(false); setView('edit'); setError(''); setCopyStatus('');
    setNotice(reset ? 'Đã xóa nội dung và kết quả trong phiên này.' : '');
  }, []);

  const analyze = useCallback(async (mode?: Sensitivity) => {
    const level = mode ?? sensitivity;
    if (!text.trim() || codePointCount(text) > 10000) return;
    const job = ++generation.current;
    renderGeneration.current++;
    analyzeController.current?.abort(); renderController.current?.abort();
    const controller = new AbortController(); analyzeController.current = controller;
    setAnalyzing(true); setRendering(false); setAnalysis(null); setSelected(new Set()); setPreview(null); setError(''); setNotice(''); setCopyStatus('');
    try {
      const result = await api.analyze(text, level, controller.signal);
      if (job !== generation.current) return;
      setAnalysis({ ...result, input: text });
      setSelected(new Set(result.spans.map(entity => entity.id)));
      setView('highlight');
      setNotice(result.spans.length ? `Đã phát hiện ${result.spans.length} lần xuất hiện. Hãy rà soát các lựa chọn.` : 'Không phát hiện trong phạm vi hỗ trợ. Điều này không xác nhận văn bản đã sạch thông tin cá nhân.');
    } catch (err) {
      if (job === generation.current && !controller.signal.aborted) setError(errorMessage(err));
    } finally { if (job === generation.current) setAnalyzing(false); }
  }, [text, sensitivity]);

  const setSensitivity = useCallback((value: Sensitivity) => {
    setSensitivityState(value);
    if (analysis && analysis.input === text) void analyze(value);
  }, [analysis, analyze, text]);

  // Manual review: replace the span list, keep choices for spans that still exist,
  // select newly added spans. IDs/placeholders always come from the backend.
  const editSpans = useCallback(async (next: { start: number; end: number; label: Label; detectors: string[] }[], added?: string) => {
    if (!analysis || analysis.input !== text) return;
    const job = generation.current;
    setEditing(true); setError('');
    try {
      const result = await api.annotate(text, analysis.document_hash, next);
      if (job !== generation.current) return;
      const key = (e: { start: number; end: number; label: string }) => `${e.start}:${e.end}:${e.label}`;
      const previous = new Map(analysis.spans.map(e => [key(e), e.id]));
      const kept = new Set([...selected].map(id => analysis.spans.find(e => e.id === id)).filter((e): e is Entity => !!e).map(key));
      renderGeneration.current++;
      setAnalysis({ ...analysis, spans: result.spans });
      setSelected(new Set(result.spans.filter(e => kept.has(key(e)) || !previous.has(key(e)) || key(e) === added).map(e => e.id)));
      setNotice(added ? 'Đã thêm vùng do bạn đánh dấu.' : 'Đã cập nhật danh sách vùng.');
    } catch (err) {
      if (job === generation.current) setError(errorMessage(err));
    } finally { if (job === generation.current) setEditing(false); }
  }, [analysis, selected, text]);
  const drafts = useCallback(() => (analysis?.spans ?? []).map(({ start, end, label, detectors }) => ({ start, end, label, detectors })), [analysis]);
  const addSpan = useCallback((start: number, end: number, label: Label) => editSpans([...drafts(), { start, end, label, detectors: ['manual'] }], `${start}:${end}:${label}`), [drafts, editSpans]);
  const removeSpans = useCallback((ids: string[]) => editSpans((analysis?.spans ?? []).filter(e => !ids.includes(e.id)).map(({ start, end, label, detectors }) => ({ start, end, label, detectors }))), [analysis, editSpans]);
  const importFile = useCallback(async (file: File) => {
    if (file.size > 200_000) { setError('File quá lớn. Hãy dùng file TXT dưới 10.000 ký tự.'); return; }
    const content = (await file.text()).replace(/^\uFEFF/, '');
    if (codePointCount(content) > 10000) { setError('File có hơn 10.000 ký tự. Hãy chia thành đoạn ngắn hơn.'); return; }
    changeText(content);
    setNotice(`Đã nhập ${file.name}. Nội dung chỉ nằm trong bộ nhớ của trang này.`);
  }, [changeText]);

  const updateSelection = useCallback((ids: string[], checked: boolean) => {
    renderGeneration.current++;
    renderController.current?.abort();
    setPreview(null); setRendering(true); setCopyStatus(''); setError('');
    setSelected(previous => {
      const next = new Set(previous);
      for (const id of ids) { if (checked) next.add(id); else next.delete(id); }
      return next;
    });
  }, []);

  useEffect(() => {
    if (!analysis || analysis.input !== text) return;
    const job = ++renderGeneration.current;
    const controller = new AbortController(); renderController.current = controller;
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
    const job = generation.current;
    const renderJob = renderGeneration.current;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(preview.masked_text);
      if (job === generation.current && renderJob === renderGeneration.current) setCopyStatus('Đã sao chép bản đã che.');
    } catch {
      if (job === generation.current && renderJob === renderGeneration.current) setCopyStatus('Không thể truy cập clipboard. Hãy chọn văn bản trong bản xem trước và sao chép thủ công.');
    }
  };
  const download = () => {
    if (!preview || rendering) return;
    const url = URL.createObjectURL(new Blob([preview.masked_text], { type: 'text/plain;charset=utf-8' }));
    const link = document.createElement('a'); link.href = url; link.download = 'privacy-slate.txt'; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  return { text, analysis, selected, preview, analyzing, rendering, view, setView, error, notice, copyStatus, changeText, analyze, updateSelection, copy, download,
    sensitivity, setSensitivity, style, setStyle, editing, addSpan, removeSpans, importFile };
}
export type WorkspaceState = ReturnType<typeof useWorkspace>;
