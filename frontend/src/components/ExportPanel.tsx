import { useEffect, useState } from 'react';
import { ArrowLeft, Copy, Download, FileText, LoaderCircle } from 'lucide-react';
import type { WorkspaceState } from '../app/useWorkspace';
import { number, type MaskStyle } from '../lib/types';
import { Notice } from './Controls';

const styles: { value: MaskStyle; name: string; example: string }[] = [
  { value: 'placeholder', name: 'Placeholder', example: 'Emily Carter → [PERSON_1]' },
  { value: 'partial', name: 'Partial mask', example: 'Emily Carter → E. C.' },
  { value: 'surrogate', name: 'Fake value', example: 'Emily Carter → Alex Morgan' },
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
        <h2 id="export-heading">Export masked copy</h2>
      </div>
      <div className="export-body">
        <fieldset className="style-options">
          <legend>Masking style</legend>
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
            Partial masking still shows initials, e-mail domains, birth years or the last few digits.
          </Notice>
        )}
        {s.style === 'surrogate' && (
          <Notice tone="warning">
            Fake values can look like real data. State clearly that the text has been anonymized.
          </Notice>
        )}
        <label className="field">
          <span>Download format</span>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value as typeof format)}
            disabled={s.exporting}
          >
            {s.exportKind && (
              <option value={s.exportKind}>
                {s.exportKind === 'docx' ? 'DOCX · keeps formatting' : 'PDF · image only'}
              </option>
            )}
            <option value="txt">TXT · plain text</option>
          </select>
        </label>
        <p className="format-note">
          {format === 'pdf'
            ? 'The exported PDF is redrawn as images and has no searchable text. Text inside existing pictures is not masked.'
            : format === 'docx'
              ? 'Formatting is kept where possible. Open the downloaded file and check it before you share it.'
              : 'Exports the masked text only. The layout, pictures and formatting of the original are not kept.'}
        </p>
        {s.source.kind === 'file' && !s.exportKind && (
          <Notice>
            This source can only be exported as TXT. Your original file is not changed.
          </Notice>
        )}
        <div className="export-summary">
          <span>
            Items to mask<strong>{number(s.selected.size)}</strong>
          </span>
          <span>
            Items kept<strong>{number(retained)}</strong>
          </span>
        </div>
        {retained > 0 && (
          <Notice tone="warning">{number(retained)} detected {retained === 1 ? 'item stays' : 'items stay'} visible in the export.</Notice>
        )}
        {!s.selected.size && format !== 'txt' && (
          <Notice tone="warning">
            Select at least one item to export a masked {format.toUpperCase()}, or download TXT.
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
            {s.exporting ? 'Creating file…' : 'Download masked copy'}
            <span className="file-extension">.{format}</span>
          </button>
          <button
            type="button"
            className="btn full"
            disabled={!ready}
            onClick={() => void s.copy()}
          >
            <Copy size={16} />
            Copy masked text
          </button>
        </div>
        <p className="text-secondary text-small">
          Read the masked copy before you share it. The app can miss things.
        </p>
        <button className="text-button" type="button" onClick={onBack}>
          <ArrowLeft size={15} />
          Back to review
        </button>
      </div>
    </aside>
  );
}
