import { useRef } from 'react';
import { AlertCircle, Check, Copy, Download, FileText, Info, LoaderCircle, LockKeyhole, ScanLine, ShieldCheck, Sparkles, Trash2 } from 'lucide-react';
import type { WorkspaceState } from '../app/useWorkspace';
import type { Example, Health } from '../lib/types';
import { codePointCount } from '../lib/offsets';
import { EntityReview } from '../components/EntityReview';
import { HighlightedText } from '../components/HighlightedText';

const exampleNames: Record<string, string> = { contact: 'Email hỗ trợ', unicode: 'Emoji & xuống dòng', ambiguous: 'Trường hợp dễ nhầm', placeholder: 'Placeholder có sẵn' };
export function Workspace({ state: s, health, examples, healthError, refreshHealth }: { state: WorkspaceState; health: Health | null; examples: Example[]; healthError: string; refreshHealth: () => void }) {
  const output = useRef<HTMLTextAreaElement>(null);
  const count = codePointCount(s.text);
  const canAnalyze = !!health?.ready && !!s.text.trim() && count <= 10000 && !s.analyzing;
  const locate = (id: string) => { s.setView('highlight'); requestAnimationFrame(() => { const element = document.getElementById(`span-${id}`); element?.scrollIntoView({ behavior: 'smooth', block: 'center' }); element?.focus({ preventScroll: true }); }); };
  return <>
    <div className="page-heading"><div><p className="eyebrow">KHÔNG GIAN LÀM VIỆC</p><h1>Rà soát trước. <span>Chia sẻ sau.</span></h1><p className="page-description">Phát hiện tên, email và số điện thoại trong văn bản tiếng Anh.<br className="desktop-break" /> Bạn quyết định phần nào được che trước khi chia sẻ.</p></div><div className="local-note"><LockKeyhole size={17} /><div><strong>Nội dung ở trên máy bạn</strong><span>Không lưu lịch sử · Không gọi AI bên ngoài</span></div></div></div>
    {healthError || (health && !health.ready) ? <div className="notice error-notice" role="alert"><AlertCircle size={19} /><span>{healthError || 'Model NER chưa sẵn sàng. Hãy kiểm tra checkpoint rồi khởi động lại backend. Không tự chuyển sang regex.'}</span><button className="text-button" onClick={refreshHealth}>Kết nối lại</button></div> : null}
    <div className="workspace-toolbar"><div className="example-picker"><Sparkles size={16} /><label htmlFor="example-select">Thử với ví dụ</label><select id="example-select" value="" disabled={!examples.length} onChange={e => { const example = examples.find(item => item.id === e.target.value); if (example) s.changeText(example.text); }}><option value="">Chọn một tình huống</option>{examples.map(example => <option key={example.id} value={example.id}>{exampleNames[example.id] ?? example.id}</option>)}</select></div><span className="engine-caption">NER tự train <span>+</span> quy tắc EMAIL / PHONE</span></div>
    <div className="workspace-grid">
      <section className="panel document-panel input-panel" aria-labelledby="input-heading">
        <div className="panel-heading"><div className="heading-label"><FileText size={19} /><h2 id="input-heading">Văn bản gốc</h2></div>{s.analysis && <div className="segmented" aria-label="Chế độ xem văn bản"><button aria-pressed={s.view === 'edit'} className={s.view === 'edit' ? 'active' : ''} onClick={() => s.setView('edit')}>Chỉnh sửa</button><button aria-pressed={s.view === 'highlight'} className={s.view === 'highlight' ? 'active' : ''} onClick={() => s.setView('highlight')}>Vùng phát hiện</button></div>}</div>
        {s.view === 'highlight' && s.analysis ? <HighlightedText text={s.text} spans={s.analysis.spans} selected={s.selected} /> : <textarea id="document-input" className="document-body input-text" aria-label="Văn bản gốc" aria-describedby="input-guidance character-count" aria-invalid={count > 10000} value={s.text} onChange={e => s.changeText(e.target.value)} spellCheck={false} placeholder={'Dán đoạn văn bản tiếng Anh tại đây…\n\nVí dụ: Hi Alice, please contact me at alice@example.com.'} />}
        <div className="input-meta"><span id="input-guidance">Tiếng Anh · tối đa 10.000 ký tự</span><span id="character-count" className={count > 10000 ? 'over-limit' : ''} aria-live="polite">{count.toLocaleString('vi-VN')} / 10.000</span></div>
        {count > 10000 && <p className="inline-error" role="alert">Văn bản vượt giới hạn 10.000 ký tự. Hãy chia thành đoạn ngắn hơn.</p>}
        <div className="panel-actions"><button className="button primary" disabled={!canAnalyze} onClick={s.analyze}>{s.analyzing ? <LoaderCircle className="spin" size={17} /> : <ScanLine size={17} />}{s.analyzing ? 'Đang phát hiện…' : 'Phát hiện thông tin'}</button><button className="button ghost" disabled={!s.text && !s.analysis} onClick={() => s.changeText('', true)}><Trash2 size={16} />Xóa</button></div>
      </section>
      <section className="panel document-panel preview-panel" aria-labelledby="preview-heading" aria-busy={s.rendering}>
        <div className="panel-heading"><div className="heading-label"><ShieldCheck size={19} /><h2 id="preview-heading">Bản xem trước</h2></div>{s.preview && <span className="soft-badge">{s.preview.replaced_occurrences} lần đã thay</span>}</div>
        {s.preview ? <textarea ref={output} className="document-body output-text" aria-label="Bản đã che" value={s.preview.masked_text} readOnly spellCheck={false} /> : <div className="preview-empty">{s.rendering || s.analyzing ? <><LoaderCircle className="spin" size={30} /><h3>{s.analyzing ? 'Đang tìm thông tin…' : 'Đang cập nhật bản che…'}</h3><p>Nội dung gốc luôn được giữ nguyên.</p></> : <><div className="empty-icon"><LockKeyhole size={26} /></div><h3>Một phiên bản sẵn sàng để rà soát</h3><p>Phát hiện thông tin ở bên trái.<br />Các vị trí được chọn sẽ thành placeholder.</p><div className="placeholder-demo" aria-hidden="true"><span>[PERSON_1]</span><span>[EMAIL_1]</span></div></>}</div>}
        <div className="preview-meta">{s.preview?.retained_occurrences ? <span className="retained-notice"><AlertCircle size={14} />Đang giữ lại {s.preview.retained_occurrences} vị trí đã phát hiện</span> : <span><Info size={14} />Hãy rà soát trước khi chia sẻ.</span>}</div>
        <div className="panel-actions"><button className="button primary" disabled={!s.preview || s.rendering} onClick={s.copy}>{s.copyStatus.startsWith('Đã') ? <Check size={17} /> : <Copy size={17} />}Sao chép bản đã che</button><button className="button secondary" disabled={!s.preview || s.rendering} onClick={s.download}><Download size={16} />Tải TXT</button></div>
      </section>
      {s.analysis && s.analysis.spans.length > 0 && <EntityReview text={s.text} spans={s.analysis.spans} selected={s.selected} update={s.updateSelection} locate={locate} />}
    </div>
    <div className="live-message" role="status" aria-live="polite">{s.copyStatus || (s.analyzing ? 'Đang phát hiện thông tin.' : s.rendering ? 'Đang cập nhật bản xem trước.' : s.notice)}</div>
    {s.copyStatus.startsWith('Không') && <button className="text-button manual-copy" onClick={() => { output.current?.focus(); output.current?.select(); }}>Chọn bản xem trước để sao chép thủ công</button>}
    {s.error && <div className="notice error-notice" role="alert"><AlertCircle size={18} /><span>{s.error}</span></div>}
    {s.analysis?.warnings.includes('OVERLAPPING_CANDIDATES_RESOLVED') && <div className="notice compact-notice"><Info size={16} />Có dự đoán chồng lấn; engine đã chọn các vùng không chồng nhau theo quy tắc ưu tiên.</div>}
    <div className="scope-note"><Info size={17} /><p>Hỗ trợ <strong>PERSON, EMAIL, PHONE</strong>. Địa chỉ, tài khoản, mật khẩu và các thông tin nhạy cảm khác có thể vẫn còn trong văn bản. Việc che thông tin không thay thế bước tự rà soát.</p></div>
  </>;
}
