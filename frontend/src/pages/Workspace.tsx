import { useEffect, useRef, useState, type DragEvent } from 'react';
import * as Menu from '@radix-ui/react-dropdown-menu';
import * as Tabs from '@radix-ui/react-tabs';
import {
  ArrowRight,
  Check,
  ChevronDown,
  FileCheck2,
  FileText,
  Keyboard,
  List,
  LoaderCircle,
  LockKeyhole,
  MoreHorizontal,
  Pencil,
  Plus,
  RotateCcw,
  ScanText,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { MAX_CHARACTERS, type WorkspaceState } from '../app/useWorkspace';
import { DetectionSettings, Modal, Notice } from '../components/Controls';
import { DocumentView } from '../components/DocumentView';
import { ExportPanel } from '../components/ExportPanel';
import { Inspector } from '../components/Inspector';
import { documentWarning } from '../lib/documentWarnings';
import { codePointCount, codePointSlice, selectionToCodePoints } from '../lib/offsets';
import {
  labelNames,
  labels,
  number,
  type Example,
  type Health,
  type Label,
} from '../lib/types';

const exampleNames: Record<string, string> = {
  support_email: 'Support e-mail',
  customer_form: 'Customer form',
  repeated_name: 'Repeated name',
  ambiguous: 'Look-alike words and numbers',
  unicode: 'Emoji and accents',
};

export function Workspace({
  s,
  health,
  examples,
  healthError,
  refreshHealth,
}: {
  s: WorkspaceState;
  health: Health | null;
  examples: Example[];
  healthError: string;
  refreshHealth: () => void;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const docRef = useRef<HTMLDivElement>(null);
  const [intakeMode, setIntakeMode] = useState('paste');
  const [view, setView] = useState('original');
  const [phase, setPhase] = useState<'review' | 'export'>('review');
  const [mobileView, setMobileView] = useState<'document' | 'entities'>('document');
  const [pending, setPending] = useState<{ start: number; end: number } | null>(null);
  const [markType, setMarkType] = useState<Label>('PERSON');
  const [dragging, setDragging] = useState(false);
  const [confirm, setConfirm] = useState<{
    title: string;
    description: string;
    run: () => void;
  } | null>(null);
  const count = codePointCount(s.text);
  const ready = !!health?.ready;
  const busy = s.extracting || s.analyzing || s.editing || s.exporting;
  const canAnalyze = ready && !!s.text.trim() && count <= MAX_CHARACTERS && !busy;
  const extracted = s.source.kind === 'file' ? s.source.extracted : null;
  const segments = extracted?.segments ?? [];
  const reviewing = !!s.analysis;
  const exporting = reviewing && phase === 'export';
  const checking = s.stage === 'checking';
  const name = s.source.kind === 'file' ? s.source.name : 'Pasted text';
  const warnings = [
    ...new Set([
      ...(extracted?.warnings ?? []),
      ...(s.analysis?.warnings ?? []),
      ...(s.preview?.warnings ?? []),
    ]),
  ].filter(
    (w) =>
      ![
        'REVIEW_OUTPUT_BEFORE_SHARING',
        'PARTIAL_MASK_KEEPS_FRAGMENTS',
        'SURROGATES_ARE_FAKE_VALUES',
        'DETECTED_ENTITIES_RETAINED_BY_SELECTION',
        'NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE',
      ].includes(w),
  );
  const pickFile = () => fileInput.current?.click();
  const askBeforeDiscard = (run: () => void, title = 'Replace the current document?') => {
    if (s.hasReviewChanges)
      setConfirm({
        title,
        description:
          'Review decisions for this document will not carry over to the new one.',
        run,
      });
    else run();
  };
  useEffect(() => {
    setPending(null);
    if (!s.analysis) {
      setPhase('review');
      setView('original');
      setMobileView('document');
    }
  }, [s.text, s.analysis?.document_hash, !!s.analysis]);
  const chooseFile = (file: File) =>
    askBeforeDiscard(() => {
      setPending(null);
      void s.loadFile(file);
    });
  const onDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files?.[0];
    if (file && !busy) chooseFile(file);
  };
  const captureSelection = () => {
    if (docRef.current) setPending(selectionToCodePoints(docRef.current, s.text));
  };
  useEffect(() => {
    if (!reviewing || view !== 'original' || exporting) return;
    const onSelectionChange = () => {
      if (!docRef.current) return;
      const next = selectionToCodePoints(docRef.current, s.text);
      // Keep the captured range while a user operates its type selector or action button.
      if (!next && !docRef.current.contains(document.activeElement)) return;
      setPending((previous) =>
        previous?.start === next?.start && previous?.end === next?.end ? previous : next,
      );
    };
    document.addEventListener('selectionchange', onSelectionChange);
    return () => document.removeEventListener('selectionchange', onSelectionChange);
  }, [reviewing, exporting, view, s.text]);
  const mark = async () => {
    if (pending && (await s.addSpan(pending.start, pending.end, markType))) {
      setPending(null);
      window.getSelection()?.removeAllRanges();
    }
  };
  const analyze = () => {
    setView('original');
    setPhase('review');
    setPending(null);
    void s.analyze();
  };
  const useExample = (example: Example) =>
    askBeforeDiscard(() => {
      s.changeText(example.text, true);
      setIntakeMode('paste');
    });
  const goExport = () => {
    setPending(null);
    setPhase('export');
    setView('masked');
    setMobileView('document');
    window.scrollTo({ top: 0, behavior: 'instant' });
  };
  const goReview = () => {
    setPhase('review');
    setView('original');
  };
  const captureStatus = s.extracting
    ? `Reading ${s.pendingFileName}…`
    : s.analyzing
      ? 'Searching for sensitive data…'
      : s.editing
        ? 'Updating items…'
        : s.copyStatus || s.notice;

  const maskedView = (
    <div className="preview-container" aria-busy={s.rendering || s.editing || s.analyzing}>
      {s.rendering || s.editing || s.analyzing ? (
        <div className="preview-state" role="status">
          <LoaderCircle size={24} className="spin" />
          <h3>Updating the masked copy…</h3>
          <p>Your changes are being applied.</p>
        </div>
      ) : s.renderError ? (
        <div className="preview-state">
          <Notice tone="error">{s.renderError}</Notice>
          <button className="btn" type="button" onClick={s.retryPreview}>
            Try again
          </button>
        </div>
      ) : s.preview ? (
        <pre
          className="document-text masked"
          tabIndex={0}
          aria-label="Masked"
          data-testid="masked-view"
        >
          {s.preview.masked_text}
        </pre>
      ) : (
        <div className="preview-state">
          <FileText size={26} />
          <p>The masked copy is not ready.</p>
          <button type="button" className="btn" onClick={s.retryPreview}>
            Create masked copy
          </button>
        </div>
      )}
    </div>
  );

  return (
    <div
      className={`workspace ${reviewing ? 'has-document' : 'intake-workspace'}`}
      onDragOver={(e) => {
        if (e.dataTransfer.types.includes('Files')) {
          e.preventDefault();
          if (!busy) setDragging(true);
        }
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setDragging(false);
      }}
      onDrop={onDrop}
    >
      <input
        ref={fileInput}
        type="file"
        hidden
        accept=".txt,.docx,.pdf,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        aria-label="Choose a TXT, DOCX or PDF file"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) chooseFile(file);
          e.target.value = '';
        }}
      />
      {reviewing ? (
        <header className="workspace-header">
          <div className="document-identity">
            <div>
              <h1 title={name}>{name}</h1>
              <p>
                {[
                  exporting ? 'Export' : 'Review',
                  extracted?.pages ? `${extracted.pages} ${extracted.pages === 1 ? 'page' : 'pages'}` : null,
                  `${number(count)} characters`,
                ]
                  .filter(Boolean)
                  .join(' · ')}
              </p>
            </div>
          </div>
          <div className="workspace-actions">
            <DetectionSettings value={s.sensitivity} onChange={s.setSensitivity} disabled={busy} />
            <Menu.Root>
              <Menu.Trigger asChild>
                <button
                  className="btn icon-only"
                  aria-label="Document options"
                  type="button"
                  disabled={busy}
                >
                  <MoreHorizontal size={20} />
                </button>
              </Menu.Trigger>
              <Menu.Portal>
                <Menu.Content className="dropdown" align="end" sideOffset={8} collisionPadding={12}>
                  <Menu.Item className="menu-item" onSelect={pickFile}>
                    <Upload size={16} />
                    Replace document
                  </Menu.Item>
                  <Menu.Item
                    className="menu-item"
                    onSelect={() => {
                      setConfirm({
                        title: 'Edit the text?',
                        description:
                          'This clears the results and review decisions. Your original file is not changed. Search the text again after editing.',
                        run: () => {
                          s.beginEdit();
                          setIntakeMode('paste');
                        },
                      });
                    }}
                  >
                    <Pencil size={16} />
                    Edit text
                  </Menu.Item>
                  <Menu.Item className="menu-item" onSelect={analyze}>
                    <ScanText size={16} />
                    Search again
                  </Menu.Item>
                  <Menu.Separator className="menu-separator" />
                  <Menu.Item
                    className="menu-item danger"
                    onSelect={() =>
                      setConfirm({
                        title: 'Clear this session?',
                        description:
                          'The document and review decisions are removed from this session. The file on your computer is not deleted.',
                        run: () => s.changeText('', true),
                      })
                    }
                  >
                    <Trash2 size={16} />
                    Clear session
                  </Menu.Item>
                </Menu.Content>
              </Menu.Portal>
            </Menu.Root>
            {!exporting && (
              <button type="button" className="btn primary" disabled={busy} onClick={goExport}>
                Preview and export
                <ArrowRight size={16} />
              </button>
            )}
          </div>
        </header>
      ) : (
        <header className="intake-heading">
          <div className="eyebrow">
            <ScanText size={15} />
            Review before you share
          </div>
          <h1>Find sensitive data</h1>
          <p>Add text or a document to find, review and mask personal data before you share it.</p>
        </header>
      )}

      {!reviewing && (
        <ol className="workflow" aria-label="Review steps">
          {['Add document', 'Review', 'Export masked copy'].map((title, i) => (
            <li
              key={title}
              className={i === 0 ? 'current' : ''}
              aria-current={i === 0 ? 'step' : undefined}
            >
              <span>{i + 1}</span>
              {title}
            </li>
          ))}
        </ol>
      )}

      {!ready && (
        <Notice tone="warning">
          <p>{healthError || 'The server is not ready. You can still prepare your text.'}</p>
          <button type="button" className="text-button" onClick={refreshHealth}>
            Reconnect
          </button>
        </Notice>
      )}
      {s.error && (
        <Notice tone="error" live>
          {s.error}
          {reviewing && <p>Your current document is unchanged.</p>}
        </Notice>
      )}
      {captureStatus && (
        <div
          className={`session-status ${s.copyStatus ? 'copy-status' : ''} ${reviewing && !busy && captureStatus.startsWith('Found ') ? 'sr-only' : ''}`}
          role="status"
          aria-live="polite"
        >
          {busy ? <LoaderCircle size={16} className="spin" /> : <Check size={15} />}
          <span>{captureStatus}</span>
          {(s.extracting || s.analyzing) && (
            <button className="text-button" type="button" onClick={s.cancel}>
              Cancel
            </button>
          )}
        </div>
      )}
      {warnings.length > 0 && (
        <div className="document-warnings">
          {warnings.map((w) => (
            <Notice key={w} tone="warning">
              {documentWarning(w)}
            </Notice>
          ))}
        </div>
      )}

      {!reviewing ? (
        <>
          <section className="intake-panel panel" aria-label="Add document">
            {checking && extracted ? (
              <>
                <div className="extraction-summary">
                  <span className="file-icon">
                    <FileCheck2 size={24} />
                  </span>
                  <div>
                    <h2>{name}</h2>
                    <p>
                      Read{' '}
                      {extracted.pages ? `${extracted.pages} ${extracted.pages === 1 ? 'page' : 'pages'}` : `${segments.length} ${segments.length === 1 ? 'section' : 'sections'}`} ·{' '}
                      {number(extracted.characters)} characters
                    </p>
                  </div>
                  <button type="button" className="btn quiet" disabled={busy} onClick={pickFile}>
                    Change file
                  </button>
                </div>
                <div className="extraction-note">
                  <strong>Check the extracted text</strong>
                  <p>
                    Check the wording and order before you search. This is the extracted text, not the layout of the original file.
                  </p>
                </div>
                <pre
                  className="extracted-text"
                  tabIndex={0}
                  role="region"
                  aria-label="Extracted text"
                >
                  {s.text}
                </pre>
              </>
            ) : (
              <Tabs.Root value={intakeMode} onValueChange={setIntakeMode}>
                <Tabs.List className="intake-tabs" aria-label="Ways to add a document">
                  <Tabs.Trigger value="paste">
                    <Pencil size={16} />
                    Paste text
                  </Tabs.Trigger>
                  <Tabs.Trigger value="file">
                    <Upload size={16} />
                    Upload file
                  </Tabs.Trigger>
                </Tabs.List>
                <Tabs.Content value="paste" className="intake-content">
                  <label className="input-label" htmlFor="document-input">
                    Text to check
                  </label>
                  <textarea
                    id="document-input"
                    className="text-input"
                    value={s.text}
                    spellCheck={false}
                    disabled={busy}
                    placeholder="Paste an e-mail, a message, a contract…"
                    onChange={(e) => s.changeText(e.target.value)}
                    onKeyDown={(e) => {
                      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && canAnalyze) {
                        e.preventDefault();
                        analyze();
                      }
                    }}
                  />
                  <div className="input-meta">
                    <span>English text only</span>
                    <span className={count > MAX_CHARACTERS ? 'error-text' : ''}>
                      {number(count)} / {number(MAX_CHARACTERS)} characters
                    </span>
                  </div>
                </Tabs.Content>
                <Tabs.Content value="file" className="file-intake">
                  <div className="upload-symbol">
                    <Upload size={28} strokeWidth={1.5} />
                  </div>
                  <h2>Drop a document here</h2>
                  <p>Or choose a file from your computer</p>
                  <button type="button" className="btn primary" disabled={busy} onClick={pickFile}>
                    <Plus size={16} />
                    Choose file
                  </button>
                  <span>TXT, DOCX, PDF · up to 10 MB, 50 pages</span>
                  <p className="text-small">Scanned PDFs need OCR installed on this computer.</p>
                </Tabs.Content>
              </Tabs.Root>
            )}
            {count > MAX_CHARACTERS && (
              <div className="intake-validation">
                <Notice tone="error">
                  The text is longer than 200,000 characters. Split it before you search.
                </Notice>
              </div>
            )}
            <div className="intake-footer">
              <DetectionSettings
                value={s.sensitivity}
                onChange={s.setSensitivity}
                disabled={busy}
              />
              {s.extracting || s.analyzing ? (
                <button type="button" className="btn" onClick={s.cancel}>
                  Cancel
                </button>
              ) : (
                <button
                  type="button"
                  className="btn primary"
                  disabled={!canAnalyze}
                  onClick={analyze}
                >
                  Search text
                  <ArrowRight size={17} />
                </button>
              )}
            </div>
          </section>
          <div className="intake-support">
            <div className="example-actions">
              <span>Try an example:</span>
              {examples.slice(0, 1).map((x) => (
                <button
                  type="button"
                  className="text-button"
                  disabled={busy}
                  key={x.id}
                  onClick={() => useExample(x)}
                >
                  {exampleNames[x.id] ?? x.id}
                  <ArrowRight size={14} />
                </button>
              ))}
              {examples.length > 1 && (
                <Menu.Root>
                  <Menu.Trigger className="text-button" disabled={busy}>
                    More examples
                    <ChevronDown size={14} />
                  </Menu.Trigger>
                  <Menu.Portal>
                    <Menu.Content className="dropdown" sideOffset={8} collisionPadding={12}>
                      {examples.slice(1).map((x) => (
                        <Menu.Item className="menu-item" key={x.id} onSelect={() => useExample(x)}>
                          {exampleNames[x.id] ?? x.id}
                        </Menu.Item>
                      ))}
                    </Menu.Content>
                  </Menu.Portal>
                </Menu.Root>
              )}
            </div>
            <details className="supported-types">
              <summary>
                Supported types of information
                <ChevronDown size={14} />
              </summary>
              <ul>
                {(health?.supported_types ?? []).map((l) => (
                  <li key={l}>{labelNames[l]}</li>
                ))}
              </ul>
              <p>
                English text only. Results depend on context. Passwords and one-time codes are not detected.
              </p>
            </details>
          </div>
          <p className="privacy-footnote">
            <LockKeyhole size={14} />
            Processed on this computer. Content stays in this session; no history is kept.
          </p>
        </>
      ) : (
        <>
          {!exporting && (
            <div className="mobile-view-switch" role="group" aria-label="Workspace view">
              <button
                type="button"
                aria-pressed={mobileView === 'document'}
                onClick={() => setMobileView('document')}
              >
                <FileText size={16} />
                Document </button>
              <button
                type="button"
                aria-pressed={mobileView === 'entities'}
                onClick={() => setMobileView('entities')}
              >
                <List size={16} />
                Items<span>{s.analysis?.spans.length}</span>
              </button>
            </div>
          )}
          <div className={`review-desk ${exporting ? 'export-desk' : ''} show-${mobileView}`}>
            {exporting ? (
              <ExportPanel s={s} onBack={goReview} />
            ) : (
              <Inspector
                key={s.analysis!.document_hash}
                s={s}
                segments={segments}
                onLocate={() => {
                  setMobileView('document');
                  setView('original');
                  requestAnimationFrame(() => docRef.current?.focus({ preventScroll: true }));
                }}
              />
            )}
            <section
              className="document-panel panel"
              aria-label={exporting ? 'Masked preview' : 'Document'}
            >
              {exporting ? (
                <>
                  <div className="document-toolbar">
                    <h2>
                      <FileCheck2 size={17} />
                      Masked preview
                    </h2>
                    <span className="document-caption">
                      {number(s.selected.size)} {s.selected.size === 1 ? 'item' : 'items'} to mask
                    </span>
                  </div>
                  {maskedView}
                </>
              ) : (
                <Tabs.Root
                  value={view}
                  onValueChange={(v) => {
                    setView(v);
                    setPending(null);
                  }}
                >
                  <div className="document-toolbar">
                    <Tabs.List className="document-tabs" aria-label="View">
                      <Tabs.Trigger value="original">Original</Tabs.Trigger>
                      <Tabs.Trigger value="masked">Masked</Tabs.Trigger>
                    </Tabs.List>
                    <Modal
                      title="Review shortcuts"
                      description="Click the document first, then use these keys."
                      trigger={
                        <button className="icon-btn" type="button" aria-label="Shortcuts">
                          <Keyboard size={17} />
                        </button>
                      }
                    >
                      <dl className="shortcut-list">
                        <div>
                          <dt>
                            <kbd>J</kbd> / <kbd>K</kbd>
                          </dt>
                          <dd>Next / previous item</dd>
                        </div>
                        <div>
                          <dt>
                            <kbd>Space</kbd>
                          </dt>
                          <dd>Mask or keep the current item</dd>
                        </div>
                        <div>
                          <dt>
                            <kbd>Delete</kbd>
                          </dt>
                          <dd>Remove an item that is not sensitive</dd>
                        </div>
                        <div>
                          <dt>
                            <kbd>M</kbd>
                          </dt>
                          <dd>Mark the selected text</dd>
                        </div>
                      </dl>
                    </Modal>
                  </div>
                  <Tabs.Content value="original">
                    <DocumentView
                      ref={docRef}
                      text={s.text}
                      spans={s.analysis!.spans}
                      selected={s.selected}
                      activeId={s.activeId}
                      pageStarts={segments.filter((x) => x.kind === 'page')}
                      onActivate={s.setActiveId}
                      onToggle={(id) => s.updateSelection([id], !s.selected.has(id))}
                      onRemove={(id) => void s.removeSpans([id])}
                      onMarkRequest={captureSelection}
                    />
                  </Tabs.Content>
                  <Tabs.Content value="masked">{maskedView}</Tabs.Content>
                </Tabs.Root>
              )}
              {!exporting && (
                <div className="document-bottom">
                  <span>
                    {view === 'original'
                      ? 'Select an item to review it · Highlight text to mark more'
                      : 'The preview follows your choices'}
                  </span>
                  <span>{number(count)} characters</span>
                </div>
              )}
              {pending && view === 'original' && !exporting && (
                <div className="selection-bar" aria-label="Mark selected text" role="group">
                  <p>
                    Selected: <strong>{codePointSlice(s.text, pending.start, pending.end)}</strong>
                  </p>
                  <div>
                    <label className="sr-only" htmlFor="mark-type">
                      Type of information
                    </label>
                    <select
                      id="mark-type"
                      value={markType}
                      onChange={(e) => setMarkType(e.target.value as Label)}
                    >
                      {(health?.supported_types ?? labels).map((l) => (
                        <option key={l} value={l}>
                          {labelNames[l]}
                        </option>
                      ))}
                    </select>
                    <button
                      className="btn primary"
                      type="button"
                      disabled={busy}
                      onClick={() => void mark()}
                    >
                      <Plus size={16} />
                      Mark as sensitive
                    </button>
                    <button
                      className="icon-btn"
                      type="button"
                      aria-label="Cancel marking"
                      onClick={() => setPending(null)}
                    >
                      <X size={17} />
                    </button>
                  </div>
                </div>
              )}
            </section>
          </div>
          {!exporting && (
            <div className="review-footer">
              <div>
                <span>
                  <strong>{number(s.selected.size)}</strong> to mask
                </span>
                <span className="retained-summary">
                  {number(s.analysis!.spans.length - s.selected.size)} kept
                </span>
                <button
                  className="btn quiet undo-button"
                  type="button"
                  disabled={!s.canUndo || busy}
                  onClick={s.undo}
                >
                  <RotateCcw size={15} />
                  Undo
                </button>
              </div>
              <span className="session-footnote">Content stays in this session</span>
            </div>
          )}
        </>
      )}
      {dragging && (
        <div className="drop-overlay">
          <Upload size={30} />
          <strong>Drop the file to read it</strong>
          <span>Your current document stays until the new file has been read.</span>
        </div>
      )}
      <Modal
        open={!!confirm}
        onOpenChange={(open) => {
          if (!open) setConfirm(null);
        }}
        title={confirm?.title ?? 'Confirm'}
        description={confirm?.description ?? ''}
      >
        <div className="confirm-actions">
          <button type="button" className="btn" onClick={() => setConfirm(null)}>
            Go back
          </button>
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              const action = confirm?.run;
              setConfirm(null);
              action?.();
            }}
          >
            Continue
          </button>
        </div>
      </Modal>
    </div>
  );
}
