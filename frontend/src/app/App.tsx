import { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Link, NavLink, Navigate, Route, Routes } from 'react-router-dom';
import { BookOpen, LockKeyhole, PanelsTopLeft, ShieldCheck } from 'lucide-react';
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
  const [healthRevision, setHealthRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api.health(controller.signal).then(result => { if (!controller.signal.aborted) { setHealth(result); setHealthError(''); } }).catch(err => { if (!controller.signal.aborted) { setHealth(null); setHealthError(errorMessage(err)); } });
    api.examples(controller.signal).then(result => { if (!controller.signal.aborted) setExamples(result); }).catch(() => { /* Examples are optional; never substitute fake analysis. */ });
    return () => controller.abort();
  }, [healthRevision]);
  const refreshHealth = useCallback(() => setHealthRevision(value => value + 1), []);
  return <BrowserRouter><a className="skip-link" href="#main-content">Đến nội dung chính</a><header className="app-header"><div className="header-inner"><Link className="brand" to="/workspace" aria-label="Privacy Slate, về Workspace"><span className="brand-symbol"><ShieldCheck size={25} strokeWidth={1.8} /></span><span>privacy<span className="brand-light"> slate</span><small>REVIEW BEFORE YOU SHARE</small></span></Link><nav aria-label="Điều hướng chính"><NavLink to="/workspace"><PanelsTopLeft size={17} />Workspace</NavLink><NavLink to="/evaluation"><BookOpen size={17} />Cách hoạt động & đánh giá</NavLink></nav><span className={`model-status ${health?.ready ? 'ready' : 'unready'}`} role="status"><span className="status-dot" />{health?.ready ? 'Model sẵn sàng' : health || healthError ? 'Chưa kết nối model' : 'Đang kết nối…'}</span></div></header><main id="main-content" className="main-container"><Routes><Route path="/workspace" element={<Workspace state={workspace} health={health} examples={examples} healthError={healthError} refreshHealth={refreshHealth} />} /><Route path="/evaluation" element={<Evaluation />} /><Route path="*" element={<Navigate to="/workspace" replace />} /></Routes></main><footer className="app-footer"><div><LockKeyhole size={14} />Không lưu nội dung · Xử lý bằng backend local</div><span>Privacy Slate <span className="footer-separator">/</span> NLP course project</span></footer></BrowserRouter>;
}
