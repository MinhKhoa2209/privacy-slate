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
  languageNames,
  number,
  type Example,
  type Health,
  type Label,
} from '../lib/types';

const exampleNames: Record<string, string> = {
  vi_form: 'Biểu mẫu tiếng Việt',
  mixed: 'Email Việt – Anh',
  contact: 'Email tiếng Anh',
  ambiguous: 'Trường hợp dễ nhầm',
  unicode: 'Emoji và xuống dòng',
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
  const name = s.source.kind === 'file' ? s.source.name : 'Văn bản dán';
  const warnings = [
    ...new Set([
      ...(extracted?.warnings ?? []),
      ...(s.analysis?.warnings ?? []),
      ...(s.preview?.warnings ?? []),
    ]),
  ].filter(
    (w) =>
      ![
        'VI_MODEL_NOT_LOADED_RULES_ONLY',
        'REVIEW_OUTPUT_BEFORE_SHARING',
        'PARTIAL_MASK_KEEPS_FRAGMENTS',
        'SURROGATES_ARE_FAKE_VALUES',
        'DETECTED_ENTITIES_RETAINED_BY_SELECTION',
        'NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE',
      ].includes(w),
  );
  const pickFile = () => fileInput.current?.click();
  const askBeforeDiscard = (run: () => void, title = 'Thay tài liệu đang làm?') => {
    if (s.hasReviewChanges)
      setConfirm({
        title,
        description:
          'Các quyết định rà soát của tài liệu này sẽ không được giữ trong tài liệu mới.',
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
    ? `Đang đọc ${s.pendingFileName}…`
    : s.analyzing
      ? 'Đang tìm thông tin nhạy cảm…'
      : s.editing
        ? 'Đang cập nhật vùng…'
        : s.copyStatus || s.notice;

  const maskedView = (
    <div className="preview-container" aria-busy={s.rendering || s.editing || s.analyzing}>
      {s.rendering || s.editing || s.analyzing ? (
        <div className="preview-state" role="status">
          <LoaderCircle size={24} className="spin" />
          <h3>Đang cập nhật bản đã che…</h3>
          <p>Các thay đổi của bạn đang được áp dụng.</p>
        </div>
      ) : s.renderError ? (
        <div className="preview-state">
          <Notice tone="error">{s.renderError}</Notice>
          <button className="btn" type="button" onClick={s.retryPreview}>
            Thử tạo lại bản đã che
          </button>
        </div>
      ) : s.preview ? (
        <pre
          className="document-text masked"
          tabIndex={0}
          aria-label="Bản đã che"
          data-testid="masked-view"
        >
          {s.preview.masked_text}
        </pre>
      ) : (
        <div className="preview-state">
          <FileText size={26} />
          <p>Bản đã che chưa sẵn sàng.</p>
          <button type="button" className="btn" onClick={s.retryPreview}>
            Tạo bản đã che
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
        aria-label="Chọn tệp TXT, DOCX hoặc PDF"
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
                  exporting ? 'Xuất bản đã che' : 'Rà soát',
                  extracted?.pages ? `${extracted.pages} trang` : null,
                  `${number(count)} ký tự`,
                  s.analysis?.language ? languageNames[s.analysis.language] : null,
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
                  aria-label="Tùy chọn tài liệu"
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
                    Thay tài liệu
                  </Menu.Item>
                  <Menu.Item
                    className="menu-item"
                    onSelect={() => {
                      setConfirm({
                        title: 'Sửa lại văn bản?',
                        description:
                          'Kết quả và quyết định rà soát sẽ được đặt lại. Tệp gốc trên máy không bị sửa. Bạn cần tìm thông tin nhạy cảm lại sau khi sửa.',
                        run: () => {
                          s.beginEdit();
                          setIntakeMode('paste');
                        },
                      });
                    }}
                  >
                    <Pencil size={16} />
                    Sửa văn bản
                  </Menu.Item>
                  <Menu.Item className="menu-item" onSelect={analyze}>
                    <ScanText size={16} />
                    Tìm lại thông tin
                  </Menu.Item>
                  <Menu.Separator className="menu-separator" />
                  <Menu.Item
                    className="menu-item danger"
                    onSelect={() =>
                      setConfirm({
                        title: 'Xóa phiên làm việc?',
                        description:
                          'Tài liệu và quyết định rà soát sẽ được bỏ khỏi phiên này. File trên máy của bạn không bị xóa.',
                        run: () => s.changeText('', true),
                      })
                    }
                  >
                    <Trash2 size={16} />
                    Xóa phiên
                  </Menu.Item>
                </Menu.Content>
              </Menu.Portal>
            </Menu.Root>
            {!exporting && (
              <button type="button" className="btn primary" disabled={busy} onClick={goExport}>
                Xem trước và xuất
                <ArrowRight size={16} />
              </button>
            )}
          </div>
        </header>
      ) : (
        <header className="intake-heading">
          <div className="eyebrow">
            <ScanText size={15} />
            Rà soát trước khi chia sẻ
          </div>
          <h1>Kiểm tra thông tin nhạy cảm</h1>
          <p>Thêm văn bản hoặc tài liệu để tìm, rà soát và che thông tin trước khi chia sẻ.</p>
        </header>
      )}

      {!reviewing && (
        <ol className="workflow" aria-label="Quy trình rà soát">
          {['Nhập tài liệu', 'Rà soát', 'Xuất bản đã che'].map((title, i) => (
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
          <p>{healthError || 'Máy chủ chưa sẵn sàng. Bạn vẫn có thể chuẩn bị nội dung.'}</p>
          <button type="button" className="text-button" onClick={refreshHealth}>
            Kết nối lại
          </button>
        </Notice>
      )}
      {s.error && (
        <Notice tone="error" live>
          {s.error}
          {reviewing && <p>Tài liệu đang làm vẫn được giữ nguyên.</p>}
        </Notice>
      )}
      {captureStatus && (
        <div
          className={`session-status ${s.copyStatus ? 'copy-status' : ''} ${reviewing && !busy && captureStatus.startsWith('Tìm thấy ') ? 'sr-only' : ''}`}
          role="status"
          aria-live="polite"
        >
          {busy ? <LoaderCircle size={16} className="spin" /> : <Check size={15} />}
          <span>{captureStatus}</span>
          {(s.extracting || s.analyzing) && (
            <button className="text-button" type="button" onClick={s.cancel}>
              Hủy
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
          <section className="intake-panel panel" aria-label="Nhập tài liệu">
            {checking && extracted ? (
              <>
                <div className="extraction-summary">
                  <span className="file-icon">
                    <FileCheck2 size={24} />
                  </span>
                  <div>
                    <h2>{name}</h2>
                    <p>
                      Đã đọc{' '}
                      {extracted.pages ? `${extracted.pages} trang` : `${segments.length} đoạn`} ·{' '}
                      {number(extracted.characters)} ký tự
                    </p>
                  </div>
                  <button type="button" className="btn quiet" disabled={busy} onClick={pickFile}>
                    Đổi tệp
                  </button>
                </div>
                <div className="extraction-note">
                  <strong>Kiểm tra bản trích xuất</strong>
                  <p>
                    Xem lại chữ và thứ tự nội dung trước khi phân tích. Đây là văn bản trích xuất,
                    không phải bố cục tệp gốc.
                  </p>
                </div>
                <pre
                  className="extracted-text"
                  tabIndex={0}
                  role="region"
                  aria-label="Văn bản trích xuất"
                >
                  {s.text}
                </pre>
              </>
            ) : (
              <Tabs.Root value={intakeMode} onValueChange={setIntakeMode}>
                <Tabs.List className="intake-tabs" aria-label="Cách nhập tài liệu">
                  <Tabs.Trigger value="paste">
                    <Pencil size={16} />
                    Dán văn bản
                  </Tabs.Trigger>
                  <Tabs.Trigger value="file">
                    <Upload size={16} />
                    Tải tài liệu
                  </Tabs.Trigger>
                </Tabs.List>
                <Tabs.Content value="paste" className="intake-content">
                  <label className="input-label" htmlFor="document-input">
                    Văn bản cần kiểm tra
                  </label>
                  <textarea
                    id="document-input"
                    className="text-input"
                    value={s.text}
                    spellCheck={false}
                    disabled={busy}
                    placeholder="Dán nội dung email, tin nhắn, hợp đồng…"
                    onChange={(e) => s.changeText(e.target.value)}
                    onKeyDown={(e) => {
                      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && canAnalyze) {
                        e.preventDefault();
                        analyze();
                      }
                    }}
                  />
                  <div className="input-meta">
                    <span>Hỗ trợ tiếng Việt và tiếng Anh</span>
                    <span className={count > MAX_CHARACTERS ? 'error-text' : ''}>
                      {number(count)} / {number(MAX_CHARACTERS)} ký tự
                    </span>
                  </div>
                </Tabs.Content>
                <Tabs.Content value="file" className="file-intake">
                  <div className="upload-symbol">
                    <Upload size={28} strokeWidth={1.5} />
                  </div>
                  <h2>Kéo tài liệu vào đây</h2>
                  <p>Hoặc chọn một tệp từ máy của bạn</p>
                  <button type="button" className="btn primary" disabled={busy} onClick={pickFile}>
                    <Plus size={16} />
                    Chọn tệp
                  </button>
                  <span>TXT, DOCX, PDF · tối đa 10 MB, 50 trang</span>
                  <p className="text-small">PDF scan cần OCR được cài trên máy.</p>
                </Tabs.Content>
              </Tabs.Root>
            )}
            {count > MAX_CHARACTERS && (
              <div className="intake-validation">
                <Notice tone="error">
                  Văn bản vượt 200.000 ký tự. Hãy chia nhỏ trước khi kiểm tra.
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
                  Hủy xử lý
                </button>
              ) : (
                <button
                  type="button"
                  className="btn primary"
                  disabled={!canAnalyze}
                  onClick={analyze}
                >
                  Tìm thông tin nhạy cảm
                  <ArrowRight size={17} />
                </button>
              )}
            </div>
          </section>
          <div className="intake-support">
            <div className="example-actions">
              <span>Thử nhanh với</span>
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
                    Ví dụ khác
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
                Các loại thông tin được hỗ trợ
                <ChevronDown size={14} />
              </summary>
              <ul>
                {(health?.supported_types ?? []).map((l) => (
                  <li key={l}>{labelNames[l]}</li>
                ))}
              </ul>
              <p>
                Khả năng nhận diện phụ thuộc ngôn ngữ và ngữ cảnh. Chưa nhận diện ngày sinh, mật
                khẩu hoặc mã OTP.
              </p>
            </details>
          </div>
          <p className="privacy-footnote">
            <LockKeyhole size={14} />
            Xử lý trên máy này. Nội dung chỉ dùng trong phiên, không lưu lịch sử.
          </p>
        </>
      ) : (
        <>
          {!exporting && (
            <div className="mobile-view-switch" role="group" aria-label="Vùng làm việc">
              <button
                type="button"
                aria-pressed={mobileView === 'document'}
                onClick={() => setMobileView('document')}
              >
                <FileText size={16} />
                Tài liệu
              </button>
              <button
                type="button"
                aria-pressed={mobileView === 'entities'}
                onClick={() => setMobileView('entities')}
              >
                <List size={16} />
                Danh sách vùng<span>{s.analysis?.spans.length}</span>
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
              aria-label={exporting ? 'Xem trước bản đã che' : 'Tài liệu'}
            >
              {exporting ? (
                <>
                  <div className="document-toolbar">
                    <h2>
                      <FileCheck2 size={17} />
                      Xem trước bản đã che
                    </h2>
                    <span className="document-caption">
                      {number(s.selected.size)} vùng được chọn che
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
                    <Tabs.List className="document-tabs" aria-label="Chế độ xem">
                      <Tabs.Trigger value="original">Bản gốc</Tabs.Trigger>
                      <Tabs.Trigger value="masked">Bản đã che</Tabs.Trigger>
                    </Tabs.List>
                    <Modal
                      title="Phím tắt rà soát"
                      description="Đặt con trỏ vào tài liệu để dùng các phím sau."
                      trigger={
                        <button className="icon-btn" type="button" aria-label="Phím tắt">
                          <Keyboard size={17} />
                        </button>
                      }
                    >
                      <dl className="shortcut-list">
                        <div>
                          <dt>
                            <kbd>J</kbd> / <kbd>K</kbd>
                          </dt>
                          <dd>Vùng tiếp theo / trước đó</dd>
                        </div>
                        <div>
                          <dt>
                            <kbd>Space</kbd>
                          </dt>
                          <dd>Che hoặc giữ nguyên vùng đang chọn</dd>
                        </div>
                        <div>
                          <dt>
                            <kbd>Delete</kbd>
                          </dt>
                          <dd>Loại vùng nhận diện nhầm</dd>
                        </div>
                        <div>
                          <dt>
                            <kbd>M</kbd>
                          </dt>
                          <dd>Đánh dấu đoạn đã bôi đen</dd>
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
                      ? 'Chọn vùng để rà soát · Bôi đen để đánh dấu thêm'
                      : 'Bản xem trước cập nhật theo lựa chọn của bạn'}
                  </span>
                  <span>{number(count)} ký tự</span>
                </div>
              )}
              {pending && view === 'original' && !exporting && (
                <div className="selection-bar" aria-label="Đánh dấu đoạn đã chọn" role="group">
                  <p>
                    Đã chọn: <strong>{codePointSlice(s.text, pending.start, pending.end)}</strong>
                  </p>
                  <div>
                    <label className="sr-only" htmlFor="mark-type">
                      Loại thông tin cần đánh dấu
                    </label>
                    <select
                      id="mark-type"
                      value={markType}
                      onChange={(e) => setMarkType(e.target.value as Label)}
                    >
                      {labels.map((l) => (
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
                      Đánh dấu thông tin
                    </button>
                    <button
                      className="icon-btn"
                      type="button"
                      aria-label="Hủy đánh dấu"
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
                  <strong>{number(s.selected.size)}</strong> vùng sẽ che
                </span>
                <span className="retained-summary">
                  {number(s.analysis!.spans.length - s.selected.size)} giữ nguyên
                </span>
                <button
                  className="btn quiet undo-button"
                  type="button"
                  disabled={!s.canUndo || busy}
                  onClick={s.undo}
                >
                  <RotateCcw size={15} />
                  Hoàn tác
                </button>
              </div>
              <span className="session-footnote">Nội dung chỉ dùng trong phiên này</span>
            </div>
          )}
        </>
      )}
      {dragging && (
        <div className="drop-overlay">
          <Upload size={30} />
          <strong>Thả tệp để đọc</strong>
          <span>Tài liệu hiện tại được giữ cho đến khi tệp mới đọc thành công.</span>
        </div>
      )}
      <Modal
        open={!!confirm}
        onOpenChange={(open) => {
          if (!open) setConfirm(null);
        }}
        title={confirm?.title ?? 'Xác nhận'}
        description={confirm?.description ?? ''}
      >
        <div className="confirm-actions">
          <button type="button" className="btn" onClick={() => setConfirm(null)}>
            Quay lại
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
            Tiếp tục
          </button>
        </div>
      </Modal>
    </div>
  );
}
