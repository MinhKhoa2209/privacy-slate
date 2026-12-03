import { useCallback, useEffect, useRef, useState } from 'react';
import { api, errorMessage } from '../lib/api';
import type { Analysis, Preview } from '../lib/types';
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

  const analyze = useCallback(async () => {
    if (!text.trim() || codePointCount(text) > 10000) return;
    const job = ++generation.current;
    renderGeneration.current++;
    analyzeController.current?.abort(); renderController.current?.abort();
    const controller = new AbortController(); analyzeController.current = controller;
    setAnalyzing(true); setRendering(false); setAnalysis(null); setSelected(new Set()); setPreview(null); setError(''); setNotice(''); setCopyStatus('');
    try {
      const result = await api.analyze(text, controller.signal);
      if (job !== generation.current) return;
      setAnalysis({ ...result, input: text });
      setSelected(new Set(result.spans.map(entity => entity.id)));
      setView('highlight');
      setNotice(result.spans.length ? `Đã phát hiện ${result.spans.length} lần xuất hiện. Hãy rà soát các lựa chọn.` : 'Không phát hiện trong phạm vi hỗ trợ. Điều này không xác nhận văn bản đã sạch thông tin cá nhân.');
    } catch (err) {
      if (job === generation.current && !controller.signal.aborted) setError(errorMessage(err));
    } finally { if (job === generation.current) setAnalyzing(false); }
  }, [text]);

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
    api.render(text, analysis, selected, controller.signal).then(result => {
      if (!controller.signal.aborted && job === renderGeneration.current) {
        if (result.document_hash !== analysis.document_hash) throw new Error('Document mismatch');
        setPreview(result); setError('');
      }
    }).catch(err => {
      if (!controller.signal.aborted && job === renderGeneration.current) setError(errorMessage(err));
    }).finally(() => { if (!controller.signal.aborted && job === renderGeneration.current) setRendering(false); });
    return () => controller.abort();
  }, [analysis, selected, text]);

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
  return { text, analysis, selected, preview, analyzing, rendering, view, setView, error, notice, copyStatus, changeText, analyze, updateSelection, copy, download };
}
export type WorkspaceState = ReturnType<typeof useWorkspace>;
