import { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, NavLink, Route, Routes, useNavigate } from 'react-router-dom';
import { api, errorMessage } from '../lib/api';
import type { Example, Health } from '../lib/types';
import { Workspace } from '../pages/Workspace';
import { Evaluation } from '../pages/Evaluation';
import { useWorkspace } from './useWorkspace';
import { CircleHelp, FileCheck2, HardDrive, LockKeyhole, ShieldCheck } from 'lucide-react';
import { Modal } from '../components/Controls';
import { labelNames } from '../lib/types';

export function App() {
  return (
    <BrowserRouter>
      <Application />
    </BrowserRouter>
  );
}

function Application() {
  const navigate = useNavigate();
  const workspace = useWorkspace();
  const [confirmHome, setConfirmHome] = useState(false);
  const [workspaceRevision, setWorkspaceRevision] = useState(0);
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState('');
  const [examples, setExamples] = useState<Example[]>([]);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api
      .health(controller.signal)
      .then((r) => {
        if (!controller.signal.aborted) {
          setHealth(r);
          setHealthError('');
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setHealth(null);
          setHealthError(errorMessage(err));
        }
      });
    api
      .examples(controller.signal)
      .then((r) => {
        if (!controller.signal.aborted) setExamples(r);
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, [revision]);
  const refreshHealth = useCallback(() => setRevision((v) => v + 1), []);
  const goHome = () => {
    setConfirmHome(false);
    workspace.changeText('', true);
    setWorkspaceRevision((value) => value + 1);
    navigate('/workspace');
    window.scrollTo({ top: 0, behavior: 'instant' });
  };
  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <header className="topbar">
        <NavLink
          className="wordmark"
          to="/workspace"
          onClick={(event) => {
            if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
              return;
            event.preventDefault();
            if (workspace.hasReviewChanges) setConfirmHome(true);
            else goHome();
          }}
        >
          <span className="brand-symbol">
            <ShieldCheck size={21} strokeWidth={1.8} />
          </span>
          Privacy Slate
        </NavLink>
        <nav aria-label="Main navigation">
          <NavLink to="/workspace">Review</NavLink>
          <NavLink to="/evaluation">Evaluation</NavLink>
        </nav>
        <div className="shell-tools">
          <span className={`model ${health?.ready ? 'ok' : 'down'}`} role="status">
            <span className="status-dot" />
            {health?.ready
              ? 'Runs on this computer'
              : health || healthError
                ? 'Not connected'
                : 'Connecting…'}
          </span>
          <Modal
            title="Using Privacy Slate"
            description="Review personal data before you share a document."
            trigger={
              <button type="button" className="help-button" aria-label="Help">
                <CircleHelp size={17} />
                <span>Help</span>
              </button>
            }
          >
            <div className="help-sections">
              <section>
                <h3>
                  <FileCheck2 size={18} />
                  Three steps to get started
                </h3>
                <ol className="help-steps">
                  <li>
                    <strong>Add a document</strong>
                    <p>
                      Paste text or choose a TXT, DOCX or PDF file. Check the extracted text before you search it.
                    </p>
                  </li>
                  <li>
                    <strong>Review each item</strong>
                    <p>
                      Select a value to see it in context. Clear its checkbox to keep it, or mark anything the app missed.
                    </p>
                  </li>
                  <li>
                    <strong>Preview and export</strong>
                    <p>Choose a masking style and a format. Read the output once more before you share it.</p>
                  </li>
                </ol>
              </section>
              <section>
                <h3>
                  <ShieldCheck size={18} />
                  What it can find
                </h3>
                <p>
                  {(health?.supported_types ?? []).map((l) => labelNames[l]).join(', ') ||
                    'Connect to the server to see the supported types.'}
                </p>
                <p>
                  The detector reads English text only and warns you about other languages. Passwords and one-time codes are not detected. An empty result does not mean a document is safe.
                </p>
              </section>
              <section>
                <h3>
                  <HardDrive size={18} />
                  Scanned PDFs and OCR
                </h3>
                <p>
                  PDFs with selectable text are read directly. Scanned PDFs need Tesseract OCR on this computer. Without it, use a DOCX file or a PDF with selectable text.
                </p>
                <p>
                  Text read by OCR can only be exported as TXT. Exported PDFs are images: they are not searchable, and text inside existing pictures is not masked.
                </p>
              </section>
              <section>
                <h3>
                  <LockKeyhole size={18} />
                  Private session
                </h3>
                <p>
                  A local server processes your content and keeps it in memory only. Nothing is saved or sent to outside services. Reloading the page ends the session.
                </p>
              </section>
              <p>The Evaluation page shows the results, method and limits of the system.</p>
            </div>
          </Modal>
        </div>
      </header>
      <main id="main">
        <Routes>
          <Route
            path="/workspace"
            element={
              <Workspace
                key={workspaceRevision}
                s={workspace}
                health={health}
                examples={examples}
                healthError={healthError}
                refreshHealth={refreshHealth}
              />
            }
          />
          <Route path="/evaluation" element={<Evaluation />} />
          <Route path="*" element={<Navigate to="/workspace" replace />} />
        </Routes>
      </main>
      <Modal
        open={confirmHome}
        onOpenChange={setConfirmHome}
        title="Return to the start screen?"
        description="This clears the text, results and review decisions of this session. Your original file is not changed."
      >
        <div className="confirm-actions">
          <button type="button" className="btn" onClick={() => setConfirmHome(false)}>
            Go back
          </button>
          <button type="button" className="btn primary" onClick={goHome}>
            Continue
          </button>
        </div>
      </Modal>
    </>
  );
}
