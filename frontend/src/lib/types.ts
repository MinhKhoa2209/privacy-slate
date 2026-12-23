export type Label =
  | 'PERSON'
  | 'EMAIL'
  | 'PHONE'
  | 'ADDRESS'
  | 'NATIONAL_ID'
  | 'TAX_ID'
  | 'PASSPORT'
  | 'BANK_ACCOUNT';
export type Sensitivity = 'balanced' | 'recall' | 'precision';
export type MaskStyle = 'placeholder' | 'partial' | 'surrogate';
export type Language = 'vi' | 'en' | 'mixed';
export interface Entity {
  id: string;
  start: number;
  end: number;
  label: Label;
  group_id: string;
  placeholder: string;
  detectors: string[];
  confidence: number | null;
}
export interface Analysis {
  document_hash: string;
  engine_version: string;
  mode: 'hybrid' | 'regex';
  sensitivity?: Sensitivity;
  language?: Language;
  segments?: { start: number; end: number; language: Language }[];
  offset_unit: 'unicode_code_point';
  spans: Entity[];
  warnings: string[];
}
export interface Preview {
  document_hash: string;
  masked_text: string;
  replaced_occurrences: number;
  retained_occurrences: number;
  unique_replacements: number;
  warnings: string[];
}
export interface Health {
  ready: boolean;
  engine_version: string | null;
  model_version?: string | null;
  vi_model_version?: string | null;
  rules_version?: string;
  reason: string | null;
  supported_types: Label[];
  limits?: { characters: number; spans: number; upload_bytes: number };
}
export interface Example {
  id: string;
  text: string;
  purpose: string;
}
export interface Segment {
  start: number;
  end: number;
  kind: 'page' | 'paragraph' | 'table' | 'header' | 'footer';
  label: string;
}
export interface Extracted {
  kind: 'txt' | 'docx' | 'pdf';
  text: string;
  characters: number;
  pages: number;
  segments: Segment[];
  warnings: string[];
}
export interface Score {
  tp: number;
  fp: number;
  fn: number;
  gold: number;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  ci95_f1?: [number, number];
}
export type ModeResult = Partial<Record<Label, Score>> & {
  micro: Score;
  documents: number;
  not_fully_masked: number;
  other_label_predictions: number;
};
export interface DatasetReport {
  id: string;
  title: string;
  language: Language;
  documents: number;
  independent: boolean;
  note: string;
  labels: Label[];
  modes: Record<Sensitivity, ModeResult>;
  ablation?: Record<string, ModeResult>;
}
export interface EvaluationData {
  status: 'current' | 'stale' | 'missing';
  checks: Record<string, boolean>;
  models: { en: string | null; vi: string | null; rules: string };
  report: null | {
    evaluated_at_utc: string;
    datasets: DatasetReport[];
    examples?: {
      dataset: string;
      kind: 'missed' | 'false_alarm';
      label: Label;
      value: string;
      context: string;
    }[];
  };
  stale_report_date: string | null;
  history: null | {
    dataset: string;
    rows: {
      name: string;
      precision: number;
      recall: number;
      f1: number;
      ci95_f1?: [number, number];
    }[];
    paired_f1?: { delta: number; ci95: [number, number] };
    note: string;
  };
  training: null | {
    model_version: string;
    seed: number;
    train_documents?: number;
    validation_documents?: number;
    validation_f1?: number;
    train_seconds?: number;
  };
  vi_training: null | {
    model_version: string;
    synthetic_dev_f1: number;
    train_seconds: number;
    data: { files: { train: { documents: number } } };
  };
  experiments: {
    rows: { exp: string; variant: string; f1: number; f1_std: number; seeds: number }[];
    decisions: { component: string; kept: boolean; f1_gain: number }[];
  };
  dataset_manifest: {
    repository: string;
    revision: string;
    license_from_dataset_card: string;
  } | null;
}
export const labels: Label[] = [
  'PERSON',
  'EMAIL',
  'PHONE',
  'ADDRESS',
  'NATIONAL_ID',
  'TAX_ID',
  'PASSPORT',
  'BANK_ACCOUNT',
];
export const labelNames: Record<Label, string> = {
  PERSON: 'Tên người',
  EMAIL: 'Email',
  PHONE: 'Số điện thoại',
  ADDRESS: 'Địa chỉ',
  NATIONAL_ID: 'CCCD/CMND',
  TAX_ID: 'Mã số thuế',
  PASSPORT: 'Hộ chiếu',
  BANK_ACCOUNT: 'Số tài khoản',
};
export const sensitivityNames: Record<Sensitivity, string> = {
  recall: 'Ưu tiên ít bỏ sót',
  balanced: 'Cân bằng',
  precision: 'Ưu tiên ít nhầm',
};
export const sensitivityHints: Record<Sensitivity, string> = {
  recall: 'Tìm thêm vùng dựa vào ngữ cảnh. Có thể nhận nhầm nhiều hơn.',
  balanced: 'Cân bằng giữa tìm đủ thông tin và hạn chế nhận nhầm.',
  precision: 'Chỉ giữ vùng có bằng chứng mạnh. Có thể bỏ sót nhiều hơn.',
};
export const styleNames: Record<MaskStyle, string> = {
  placeholder: 'Nhãn thay thế [PERSON_1]',
  partial: 'Che một phần',
  surrogate: 'Giá trị giả',
};
export const languageNames: Record<Language, string> = {
  vi: 'Tiếng Việt',
  en: 'Tiếng Anh',
  mixed: 'Việt – Anh',
};
export const percent = (value: number | null | undefined, digits = 2) =>
  value == null
    ? '–'
    : new Intl.NumberFormat('vi-VN', {
        style: 'percent',
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(value);
export const number = (value?: number | null) =>
  value == null ? '–' : new Intl.NumberFormat('vi-VN').format(value);
export function detectorName(detector: string): string {
  if (detector === 'manual') return 'Bạn đánh dấu';
  if (detector === 'ner:self-trained-vi') return 'Model tiếng Việt';
  if (detector.startsWith('ner:')) return 'Model tiếng Anh';
  if (detector.includes('cue')) return 'Quy tắc + nhãn trường';
  return 'Quy tắc';
}
