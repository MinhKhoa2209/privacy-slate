import { useState, type ReactNode } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import * as Popover from '@radix-ui/react-popover';
import { AlertCircle, CheckCircle2, Info, SlidersHorizontal, X } from 'lucide-react';
import { sensitivityHints, sensitivityNames, type Sensitivity } from '../lib/types';

export function Modal({
  trigger,
  title,
  description,
  children,
  open,
  onOpenChange,
  className = '',
}: {
  trigger?: ReactNode;
  title: string;
  description: string;
  children: ReactNode;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  className?: string;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      {trigger && <Dialog.Trigger asChild>{trigger}</Dialog.Trigger>}
      <Dialog.Portal>
        <Dialog.Overlay className="modal-overlay" />
        <Dialog.Content className={`modal ${className}`}>
          <div className="modal-heading">
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close className="icon-btn" aria-label="Đóng">
              <X size={20} />
            </Dialog.Close>
          </div>
          <Dialog.Description className="modal-description">{description}</Dialog.Description>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function Notice({
  children,
  tone = 'info',
  live = false,
}: {
  children: ReactNode;
  tone?: 'info' | 'warning' | 'error' | 'success';
  live?: boolean;
}) {
  const Icon =
    tone === 'error' || tone === 'warning' ? AlertCircle : tone === 'success' ? CheckCircle2 : Info;
  return (
    <div
      className={`notice ${tone}`}
      {...(live ? { role: tone === 'error' ? 'alert' : 'status' } : {})}
    >
      <Icon size={17} aria-hidden="true" />
      <div>
        {(tone === 'error' || tone === 'warning') && (
          <strong className="notice-label">{tone === 'error' ? 'Lỗi' : 'Lưu ý'}</strong>
        )}
        {children}
      </div>
    </div>
  );
}

export function DetectionSettings({
  value,
  onChange,
  disabled = false,
}: {
  value: Sensitivity;
  onChange: (value: Sensitivity) => void;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState(value);
  return (
    <Popover.Root
      open={open}
      onOpenChange={(next) => {
        if (next) setDraft(value);
        setOpen(next);
      }}
    >
      <Popover.Trigger asChild>
        <button className="btn settings-btn" disabled={disabled} type="button">
          <SlidersHorizontal size={16} />
          <span>
            Độ nhạy: <strong>{sensitivityNames[value]}</strong>
          </span>
        </button>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          className="popover"
          align="end"
          sideOffset={8}
          collisionPadding={16}
          aria-label="Thiết lập phát hiện"
        >
          <div className="popover-heading">
            <h2>Thiết lập phát hiện</h2>
            <Popover.Close className="icon-btn" aria-label="Đóng thiết lập">
              <X size={17} />
            </Popover.Close>
          </div>
          <fieldset className="sensitivity-options">
            <legend className="sr-only">Độ nhạy</legend>
            {(['precision', 'balanced', 'recall'] as Sensitivity[]).map((level) => (
              <label className={`radio-option ${draft === level ? 'chosen' : ''}`} key={level}>
                <input
                  type="radio"
                  name="sensitivity"
                  value={level}
                  checked={draft === level}
                  onChange={() => setDraft(level)}
                />
                <span>
                  <strong>{sensitivityNames[level]}</strong>
                  <small>{sensitivityHints[level]}</small>
                </span>
              </label>
            ))}
          </fieldset>
          <p className="text-secondary text-small">
            Đổi độ nhạy sẽ tìm lại trên cùng tài liệu. Các quyết định thủ công được giữ lại.
          </p>
          <button
            className="btn primary full apply-settings"
            type="button"
            onClick={() => {
              setOpen(false);
              if (draft !== value) onChange(draft);
            }}
          >
            Áp dụng
          </button>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
