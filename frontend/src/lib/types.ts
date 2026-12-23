export type Label =
  | 'PERSON'
  | 'EMAIL'
  | 'PHONE'
  | 'ADDRESS'
  | 'DATE_OF_BIRTH'
  | 'GOV_ID'
  | 'CREDIT_CARD'
  | 'BANK_ACCOUNT'
  | 'IP_ADDRESS';
export type Sensitivity = 'balanced' | 'recall';
export type MaskStyle = 'placeholder' | 'partial' | 'surrogate';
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
  documents: number;
  independent: boolean;
  note: string;
  labels: Label[];
  modes: Record<Sensitivity, ModeResult>;
}
export interface EvaluationData {
  status: 'current' | 'stale' | 'missing';
  checks: Record<string, boolean>;
  models: { en: string | null; rules: string };
  report: null | {
    evaluated_at_utc: string;
    datasets: DatasetReport[];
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
  'DATE_OF_BIRTH',
  'GOV_ID',
  'CREDIT_CARD',
  'BANK_ACCOUNT',
  'IP_ADDRESS',
];
export const labelNames: Record<Label, string> = {
  PERSON: 'Name',
  EMAIL: 'Email',
  PHONE: 'Phone number',
  ADDRESS: 'Address',
  DATE_OF_BIRTH: 'Date of birth',
  GOV_ID: 'Government ID',
  CREDIT_CARD: 'Credit card',
  BANK_ACCOUNT: 'Bank account',
  IP_ADDRESS: 'IP address',
};
export const sensitivityNames: Record<Sensitivity, string> = {
  balanced: 'Balanced',
  recall: 'Catch more',
};
export const sensitivityHints: Record<Sensitivity, string> = {
  balanced: 'The best balance between finding everything and avoiding false alarms.',
  recall: 'Adds context rules to miss less. Expect more false alarms to review.',
};
export const percent = (value: number | null | undefined, digits = 2) =>
  value == null
    ? '–'
    : new Intl.NumberFormat('en-US', {
        style: 'percent',
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(value);
export const number = (value?: number | null) =>
  value == null ? '–' : new Intl.NumberFormat('en-US').format(value);
export function detectorName(detector: string): string {
  if (detector === 'manual') return 'You';
  if (detector.startsWith('ner:')) return 'Language model';
  return 'Context rule';
}
