export type Label = 'PERSON' | 'EMAIL' | 'PHONE';
export type Mode = 'regex' | 'ner' | 'hybrid';
export interface Entity { id: string; start: number; end: number; label: Label; group_id: string; placeholder: string; detectors: string[]; confidence: null }
export interface Analysis { document_hash: string; engine_version: string; mode: 'hybrid' | 'regex'; offset_unit: 'unicode_code_point'; spans: Entity[]; warnings: string[] }
export interface Preview { document_hash: string; masked_text: string; replaced_occurrences: number; retained_occurrences: number; unique_replacements: number; warnings: string[] }
export interface Health { ready: boolean; engine_version: string | null; reason: string | null; supported_types: Label[] }
export interface Example { id: string; text: string; purpose: string }
export interface Score { tp: number; fp: number; fn: number; gold: number; predicted: number; precision: number | null; recall: number | null; f1: number | null }
export type Result = Record<Label | 'micro', Score> & { documents: number; masking: { gold_entities_not_fully_masked: number; gold_entities_not_fully_masked_rate: number; documents_with_remaining_gold: number; non_gold_characters_selected: number } };
export interface ErrorExample { mode: Mode; category: string; label: Label; value: string; context: string; uid: string; start: number; end: number; related: { value: string; label: Label }[] }
export interface Evaluation {
  status: 'not_evaluated' | 'evaluated' | 'stale_checkpoint';
  metrics: { model_version: string; rules_version: string; split: string; evaluated_at_utc: string; results: Record<Mode, Result>; legacy_hybrid_on_same_holdout?: Result; model_selection: string } | null;
  training: { best_epoch: number; train_documents: number; validation_documents: number; validation_best_f1: number; elapsed_seconds: number; seed: number; backend: string; config: { batch_tokens: number; dropout: number; learning_rate: number }; history: { epoch: number; train_loss: number; validation: { micro: Score } }[] } | null;
  dataset_manifest: { repository: string; revision: string; license_from_dataset_card: string } | null;
  dataset_audit: { observed_source_splits: Record<string, number>; splits: Record<string, { clean_records: number; invalid_records: number; duplicate_records: number }> } | null;
  error_examples: { source: string; examples: ErrorExample[] } | null;
}
export const labels: Label[] = ['PERSON', 'EMAIL', 'PHONE'];
export const labelNames: Record<Label, string> = { PERSON: 'Tên người', EMAIL: 'Email', PHONE: 'Điện thoại' };
export const percent = (value: number | null | undefined) => value == null ? 'N/A' : new Intl.NumberFormat('vi-VN', { style: 'percent', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value);
export const number = (value: number) => new Intl.NumberFormat('vi-VN').format(value);
