import { useEffect, useState } from 'react';
import { ArrowLeft, Copy, Download, FileText, LoaderCircle } from 'lucide-react';
import type { WorkspaceState } from '../app/useWorkspace';
import { number, type MaskStyle } from '../lib/types';
import { Notice } from './Controls';

const styles: { value: MaskStyle; name: string; example: string }[] = [
  { value: 'placeholder', name: 'Nhãn thay thế', example: 'Nguyễn Văn An → [PERSON_1]' },
  { value: 'partial', name: 'Che một phần', example: 'Giữ lại một phần tên, email hoặc số' },
  { value: 'surrogate', name: 'Giá trị giả', example: 'Thay bằng dữ liệu mẫu nhất quán' },
];

export function ExportPanel({ s, onBack }: { s: WorkspaceState; onBack: () => void }) {
  const [format, setFormat] = useState<'txt' | 'docx' | 'pdf'>(s.exportKind ?? 'txt');
  useEffect(() => {
    setFormat(s.exportKind ?? 'txt');
  }, [s.exportKind, s.source]);
  const ready = !!s.preview && !s.rendering && !s.editing && !s.extracting && !s.exporting;
  const retained = (s.analysis?.spans.length ?? 0) - s.selected.size;
  return (
    <aside className="export-panel panel" aria-labelledby="export-heading">
      <div className="panel-heading">
        <FileText size={18} />
        <h2 id="export-heading">Xuất bản đã che</h2>
      </div>
      <div className="export-body">
        <fieldset className="style-options">
          <legend>Cách che thông tin</legend>
          {styles.map((item) => (
            <label
              key={item.value}
              className={`radio-option ${s.style === item.value ? 'chosen' : ''}`}
            >
              <input
                type="radio"
                name="mask-style"
                value={item.value}
                checked={s.style === item.value}
                disabled={s.exporting}
                onChange={() => s.setStyle(item.value)}
              />
              <span>
                <strong>{item.name}</strong>
                <small>{item.example}</small>
              </span>
            </label>
          ))}
        </fieldset>
        {s.style === 'partial' && (
          <Notice tone="warning">
            Che một phần vẫn để lộ chữ cái đầu, tên miền hoặc vài số cuối.
          </Notice>
        )}
        {s.style === 'surrogate' && (
          <Notice tone="warning">
            Giá trị giả có thể trông như dữ liệu thật. Hãy ghi rõ văn bản đã được ẩn danh.
          </Notice>
        )}
        <label className="field">
          <span>Định dạng tải xuống</span>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value as typeof format)}
            disabled={s.exporting}
          >
            {s.exportKind && (
              <option value={s.exportKind}>
                {s.exportKind === 'docx' ? 'DOCX · giữ định dạng' : 'PDF · dạng ảnh'}
              </option>
            )}
            <option value="txt">TXT · văn bản thuần</option>
          </select>
        </label>
        <p className="format-note">
          {format === 'pdf'
            ? 'PDF đầu ra được vẽ lại thành ảnh và không còn lớp chữ để tìm kiếm. Chữ vốn nằm trong ảnh chưa được che.'
            : format === 'docx'
              ? 'Giữ định dạng theo khả năng xuất của hệ thống. Hãy mở tệp đã tải để kiểm tra lại trước khi chia sẻ.'
              : 'Chỉ xuất văn bản trích xuất đã che. Bố cục, hình ảnh và định dạng của tài liệu gốc không được giữ lại.'}
        </p>
        {s.source.kind === 'file' && !s.exportKind && (
          <Notice>
            Chỉ xuất được văn bản TXT cho nguồn này. Tệp gốc trên máy không bị thay đổi.
          </Notice>
        )}
        <div className="export-summary">
          <span>
            Vùng được chọn che<strong>{number(s.selected.size)}</strong>
          </span>
          <span>
            Vùng giữ nguyên<strong>{number(retained)}</strong>
          </span>
        </div>
        {retained > 0 && (
          <Notice tone="warning">Có {number(retained)} vùng được giữ nguyên trong bản xuất.</Notice>
        )}
        {!s.selected.size && format !== 'txt' && (
          <Notice tone="warning">
            Chọn ít nhất một vùng để xuất {format.toUpperCase()} đã che, hoặc tải văn bản TXT.
          </Notice>
        )}
        <div className="export-actions">
          <button
            type="button"
            className="btn primary full"
            disabled={!ready || (format !== 'txt' && !s.selected.size)}
            onClick={() => (format === 'txt' ? s.download() : void s.exportOriginal())}
          >
            {s.exporting ? <LoaderCircle size={17} className="spin" /> : <Download size={17} />}
            {s.exporting ? 'Đang tạo tệp…' : 'Tải bản đã che'}
            <span className="file-extension">.{format}</span>
          </button>
          <button
            type="button"
            className="btn full"
            disabled={!ready}
            onClick={() => void s.copy()}
          >
            <Copy size={16} />
            Sao chép văn bản đã che
          </button>
        </div>
        <p className="text-secondary text-small">
          Đọc lại bản đã che trước khi chia sẻ. Hệ thống có thể bỏ sót thông tin.
        </p>
        <button className="text-button" type="button" onClick={onBack}>
          <ArrowLeft size={15} />
          Quay lại rà soát
        </button>
      </div>
    </aside>
  );
}
