import { useRef, useState, type DragEvent } from 'react';
import { Check, LoaderCircle, Upload } from 'lucide-react';
import { MAX_CHARACTERS, type WorkspaceState } from '../app/useWorkspace';
import { DocumentView } from '../components/DocumentView';
import { Inspector } from '../components/Inspector';
import { codePointCount, codePointSlice, selectionToCodePoints } from '../lib/offsets';
import { labelNames, labels, languageNames, number, sensitivityHints, sensitivityNames, type Example, type Health, type Label, type Sensitivity } from '../lib/types';

const exampleNames: Record<string, string> = { vi_form: 'Biểu mẫu tiếng Việt', mixed: 'Email Việt – Anh', contact: 'Email tiếng Anh', ambiguous: 'Trường hợp dễ nhầm', unicode: 'Emoji và xuống dòng' };
const warningText = (w: string) => w.startsWith('EMPTY_PAGES:') ? `Trang ${w.split(':')[1].replaceAll(',', ', ')} không có chữ, có thể là ảnh scan. Nội dung các trang này không được kiểm tra.`
  : w === 'DIACRITICS_DETACHED' ? 'Dấu tiếng Việt bị tách rời khỏi chữ (font của PDF thiếu ký tự). Nhận diện tên sẽ kém chính xác; nên dùng bản DOCX nếu có.'
  : w === 'GARBLED_TEXT' ? 'Có nhiều ký tự không đọc được trong bản trích xuất.'
  : w === 'TEXT_BOXES_SKIPPED' ? 'Tài liệu có text box; nội dung trong text box không được kiểm tra (khi tải .docx đã che, các giá trị đã chọn vẫn được thay cả trong text box).'
  : w === 'OCR_USED' ? 'PDF là bản scan nên chữ được nhận dạng bằng OCR (Tesseract). OCR có thể đọc sai; hãy so với tệp gốc trước khi tin kết quả.'
  : w === 'OCR_NO_VIETNAMESE' ? 'Tesseract chưa có gói tiếng Việt (vie); dấu tiếng Việt có thể bị đọc sai.' : w;

export function Workspace({ s, health, examples, healthError, refreshHealth }: { s: WorkspaceState; health: Health | null; examples: Example[]; healthError: string; refreshHealth: () => void }) {
  const fileInput = useRef<HTMLInputElement>(null);
  const docRef = useRef<HTMLDivElement>(null);
  const [view, setView] = useState<'original' | 'masked'>('original');
  const [pending, setPending] = useState<{ start: number; end: number } | null>(null);
  const [dragging, setDragging] = useState(false);
  const count = codePointCount(s.text);
  const ready = !!health?.ready;
  const canAnalyze = ready && !!s.text.trim() && count <= MAX_CHARACTERS && !s.analyzing && !s.extracting;
  const extracted = s.source.kind === 'file' ? s.source.extracted : null;
  const segments = extracted?.segments ?? [];
  const busy = s.extracting || s.analyzing;
  const pickFile = () => fileInput.current?.click();
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDragging(false); const f = e.dataTransfer.files?.[0]; if (f) { setView('original'); void s.loadFile(f); } };
  const captureSelection = () => { if (docRef.current) setPending(selectionToCodePoints(docRef.current, s.text)); };
  const mark = (label: Label) => { if (pending) { void s.addSpan(pending.start, pending.end, label); setPending(null); window.getSelection()?.removeAllRanges(); } };
  const status = s.extracting ? 'Đang đọc tệp…' : s.analyzing ? 'Đang tìm thông tin nhạy cảm…' : s.editing ? 'Đang cập nhật danh sách vùng…' : s.copyStatus || s.notice;

  return <div className="workspace" onDragOver={e => { e.preventDefault(); setDragging(true); }} onDragLeave={e => { if (e.currentTarget === e.target) setDragging(false); }} onDrop={onDrop}>
    <h1 className="sr-only">Rà soát tài liệu</h1>
    <div className="docbar">
      <div className="doc-meta">
        <strong>{extracted && s.source.kind === 'file' ? s.source.name : s.text ? 'Văn bản dán' : 'Tài liệu mới'}</strong>
        <span>{[extracted?.pages ? `${extracted.pages} trang` : null, s.text ? `${number(count)} ký tự` : null, s.analysis?.language ? languageNames[s.analysis.language] : null].filter(Boolean).join(' · ')}</span>
      </div>
      <div className="doc-actions">
        <div className="segmented" role="group" aria-label="Độ nhạy">
          {(['precision', 'balanced', 'recall'] as Sensitivity[]).map(level => <button key={level} type="button" aria-pressed={s.sensitivity === level} title={sensitivityHints[level]} onClick={() => s.setSensitivity(level)}>{sensitivityNames[level]}</button>)}
        </div>
        {busy ? <button type="button" className="btn" onClick={s.cancel}>Hủy</button>
          : <button type="button" className="btn primary" disabled={!canAnalyze} onClick={() => { setView('original'); void s.analyze(); }}>{s.analysis ? 'Phát hiện lại' : 'Phát hiện'}</button>}
        <button type="button" className="btn" onClick={pickFile} disabled={busy}><Upload size={16} />Tải tệp</button>
        <button type="button" className="btn quiet" disabled={!s.text && !s.analysis} onClick={() => { setView('original'); s.changeText('', true); }}>Xóa phiên</button>
        <input ref={fileInput} type="file" hidden accept=".txt,.docx,.pdf,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" aria-label="Chọn tệp TXT, DOCX hoặc PDF" onChange={e => { const f = e.target.files?.[0]; if (f) { setView('original'); void s.loadFile(f); } e.target.value = ''; }} />
      </div>
    </div>
    <div className={`statusline ${s.error ? 'error' : ''}`} role="status" aria-live="polite">
      {busy && <LoaderCircle className="spin" size={15} />}
      <span>{s.error || status || (ready ? '' : healthError || 'Model chưa sẵn sàng.')}</span>
      {!ready && (healthError || health) && <button type="button" className="link" onClick={refreshHealth}>Kết nối lại</button>}
    </div>
    <div className={`desk ${s.stage === 'reviewing' ? 'with-inspector' : ''}`}>
      <section className="pane" aria-label="Tài liệu">
        {s.stage === 'reviewing' && s.analysis && <div className="pane-tabs" role="tablist" aria-label="Chế độ xem">
          <button role="tab" type="button" aria-selected={view === 'original'} onClick={() => setView('original')}>Gốc</button>
          <button role="tab" type="button" aria-selected={view === 'masked'} onClick={() => setView('masked')} disabled={!s.preview}>Đã che</button>
          <span className="pane-hint">J/K chuyển vùng · Space bật/tắt · Delete xóa · M đánh dấu</span>
        </div>}
        {s.stage === 'checking' && extracted && <div className="check-head">
          <ol className="stepper" aria-label="Các bước xử lý tệp">
            <li className="done"><Check size={14} />Tải lên</li><li className="done"><Check size={14} />Trích xuất</li><li aria-current="step">Kiểm tra</li><li>Phân tích</li>
          </ol>
          <p><strong>{extracted.pages ? `${extracted.pages} trang` : `${segments.length} đoạn`}, {number(extracted.characters)} ký tự.</strong> Hãy xem nhanh bản trích xuất dưới đây trước khi phân tích.</p>
          {extracted.warnings.map(w => <p key={w} className="warn-text">{warningText(w)}</p>)}
          <p className="muted small">Ứng dụng kiểm tra và che trên văn bản trích xuất. Tệp gốc không bị sửa.</p>
          <div className="row"><button type="button" className="btn primary" disabled={!canAnalyze} onClick={() => void s.analyze()}>Phân tích</button><button type="button" className="btn" onClick={pickFile}>Chọn tệp khác</button></div>
        </div>}
        {s.stage === 'reviewing' && s.analysis ? (view === 'masked' && s.preview
          ? <pre className="document-text masked" tabIndex={0} aria-label="Bản đã che" data-testid="masked-view">{s.preview.masked_text}</pre>
          : <DocumentView ref={docRef} text={s.text} spans={s.analysis.spans} selected={s.selected} activeId={s.activeId}
              pageStarts={segments.filter(x => x.kind === 'page')} onActivate={s.setActiveId}
              onToggle={id => s.updateSelection([id], !s.selected.has(id))} onRemove={id => void s.removeSpans([id])} onMarkRequest={captureSelection} />)
          : s.stage === 'checking' || s.stage === 'extracting' || (s.analyzing && s.source.kind === 'file')
            ? <pre className="document-text extracted" tabIndex={0} aria-label="Văn bản trích xuất" aria-busy={busy}>{s.text || ' '}</pre>
            : <div className={`dropzone ${dragging ? 'over' : ''}`}>
              <textarea className="document-text input" aria-label="Văn bản cần kiểm tra" value={s.text} spellCheck={false} disabled={s.analyzing}
                placeholder="Dán văn bản hoặc kéo tệp vào đây" onChange={e => s.changeText(e.target.value)}
                onKeyDown={e => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && canAnalyze) { e.preventDefault(); void s.analyze(); } }} />
              {!s.text && <p className="drop-hint">TXT, DOCX, PDF có chữ · tối đa 10 MB · xử lý trên máy này. <button type="button" className="link" onClick={pickFile}>Chọn tệp</button></p>}
              {dragging && <div className="drop-overlay" aria-hidden="true">Thả tệp để đọc</div>}
            </div>}
        {pending && view === 'original' && s.stage === 'reviewing' && <div className="markbar" role="group" aria-label="Đánh dấu đoạn đã chọn">
          <span>Đánh dấu “{codePointSlice(s.text, pending.start, pending.end).slice(0, 40)}” là</span>
          {labels.map(label => <button key={label} type="button" className="chip" data-label={label} disabled={s.editing} onClick={() => mark(label)}>{labelNames[label]}</button>)}
          <button type="button" className="link" onClick={() => setPending(null)}>Hủy</button>
        </div>}
        {count > MAX_CHARACTERS && <p className="error-text" role="alert">Văn bản dài hơn 200.000 ký tự. Hãy chia nhỏ.</p>}
      </section>
      {s.stage === 'reviewing' ? <Inspector s={s} segments={segments} /> : <aside className="guide" aria-label="Hướng dẫn">
        <h2>Ứng dụng tìm gì</h2>
        <p>Tên người, email, số điện thoại trong văn bản tiếng Việt và tiếng Anh. Với tiếng Việt còn có CCCD/CMND, mã số thuế, hộ chiếu và số tài khoản, nhưng chỉ khi có nhãn đi kèm như “CCCD:” hoặc “STK”.</p>
        <p className="muted">Địa chỉ, ngày sinh, mật khẩu và các mã khác chưa được nhận diện. Không tìm thấy gì không có nghĩa là văn bản đã an toàn.</p>
        {examples.length > 0 && <><h2>Thử với ví dụ</h2><ul className="examples">{examples.map(x => <li key={x.id}><button type="button" className="link" onClick={() => { setView('original'); s.changeText(x.text); }}>{exampleNames[x.id] ?? x.id}</button></li>)}</ul></>}
        <p className="muted small">Nội dung chỉ nằm trong bộ nhớ của trang và máy chủ cục bộ; không lưu lịch sử, không gửi ra ngoài.</p>
      </aside>}
    </div>
  </div>;
}
