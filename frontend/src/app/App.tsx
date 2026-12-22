import { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, NavLink, Route, Routes } from 'react-router-dom';
import { api, errorMessage } from '../lib/api';
import type { Example, Health } from '../lib/types';
import { Workspace } from '../pages/Workspace';
import { Evaluation } from '../pages/Evaluation';
import { useWorkspace } from './useWorkspace';

export function App() {
  const workspace = useWorkspace();
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState('');
  const [examples, setExamples] = useState<Example[]>([]);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api.health(controller.signal).then(r => { if (!controller.signal.aborted) { setHealth(r); setHealthError(''); } })
      .catch(err => { if (!controller.signal.aborted) { setHealth(null); setHealthError(errorMessage(err)); } });
    api.examples(controller.signal).then(r => { if (!controller.signal.aborted) setExamples(r); }).catch(() => undefined);
    return () => controller.abort();
  }, [revision]);
  const refreshHealth = useCallback(() => setRevision(v => v + 1), []);
  return <BrowserRouter>
    <a className="skip-link" href="#main">Đến nội dung chính</a>
    <header className="topbar">
      <span className="wordmark">Privacy Slate</span>
      <nav aria-label="Điều hướng chính"><NavLink to="/workspace">Rà soát</NavLink><NavLink to="/evaluation">Đánh giá</NavLink></nav>
      <span className={`model ${health?.ready ? 'ok' : 'down'}`} role="status">{health?.ready ? 'Model sẵn sàng' : health || healthError ? 'Model chưa sẵn sàng' : 'Đang kết nối…'}</span>
    </header>
    <main id="main">
      <Routes>
        <Route path="/workspace" element={<Workspace s={workspace} health={health} examples={examples} healthError={healthError} refreshHealth={refreshHealth} />} />
        <Route path="/evaluation" element={<Evaluation />} />
        <Route path="*" element={<Navigate to="/workspace" replace />} />
      </Routes>
    </main>
  </BrowserRouter>;
}
