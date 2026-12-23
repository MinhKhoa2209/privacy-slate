import type { Analysis, Entity, EvaluationData, Example, Extracted, Health, Label, MaskStyle, Preview, Sensitivity } from './types';

export class ApiError extends Error {
  constructor(public code: string, public status = 0) { super(code); }
}
const messages: Record<string, string> = {
  OFFLINE: 'Cannot reach the local server. Check the server window, then try again.',
  TIMEOUT: 'This is taking longer than expected. Try again or split the document.',
  NER_CHECKPOINT_NOT_READY: 'The model is not ready. Check the checkpoint, then restart the server.',
  DOCUMENT_CHANGED: 'The text has changed. Search it again.',
  TOO_MANY_ENTITIES: 'Too many items (over 5,000). Split the document.',
  PAYLOAD_TOO_LARGE: 'The content is over the upload limit.',
  INVALID_OR_OVERLAPPING_SPANS: 'The new item overlaps an existing one. Remove the old item first.',
  EMPTY_SPAN: 'The selection contains only spaces.',
  INVALID_REQUEST: 'The text is not valid (up to 200,000 characters, not only spaces).',
  EMPTY_FILE: 'The file is empty.',
  FILE_TOO_LARGE: 'The file is larger than 10 MB.',
  TOO_MANY_PAGES: 'The document has more than 50 pages. Split it into several files.',
  TOO_MANY_CHARACTERS: 'The extracted text is longer than 200,000 characters. Split the document.',
  PASSWORD_PROTECTED: 'The file is password-protected. Unlock it, then upload it again.',
  NO_TEXT_LAYER: 'No text could be read from this PDF. It looks scanned; check that Tesseract OCR is installed (see docs/user_guide.md).',
  TRACKED_CHANGES: 'The DOCX file still has tracked changes. Accept or reject them in Word, then upload it again.',
  HAS_COMMENTS: 'The DOCX file has comments. Delete them in Word, then upload it again.',
  EXPORT_INCOMPLETE: 'Some items could not be masked in the original file. Use the masked TXT instead.',
  FILE_DOES_NOT_MATCH_TEXT: 'The text was edited after upload, so the original file cannot be exported. Use the masked TXT instead.',
  EXPORT_NEEDS_TEXT_LAYER: 'Text read by OCR can only be exported as TXT.',
  EXPORT_NEEDS_DOCX_OR_PDF: 'Only DOCX and PDF files can be exported in their own format.',
  NOTHING_SELECTED: 'No item is selected for masking.',
  CORRUPTED: 'The file could not be read. It may be damaged.',
  LEGACY_DOC: 'The old .doc format is not supported. Save the file as .docx.',
  UNSUPPORTED_TYPE: 'Only TXT, DOCX and PDF files are supported.',
  UNSUPPORTED_ENCODING: 'The TXT file is not UTF-8 or UTF-16. Save it with UTF-8 encoding.',
};
export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return 'The request did not finish. Your text is unchanged, so you can try again.';
  return messages[error.code] ?? 'The request did not finish. Your text is unchanged, so you can try again.';
}

async function request<T>(path: string, body?: unknown, signal?: AbortSignal, options: { allow503?: boolean; raw?: Blob } = {}): Promise<T> {
  const controller = new AbortController();
  let timeout = false;
  const cancel = () => controller.abort();
  if (signal?.aborted) controller.abort();
  signal?.addEventListener('abort', cancel, { once: true });
  const timer = setTimeout(() => { timeout = true; controller.abort(); }, 120000);
  const post = body !== undefined || options.raw !== undefined;
  try {
    const response = await fetch(`/api/v1/${path}`, {
      method: post ? 'POST' : 'GET', signal: controller.signal, cache: 'no-store',
      headers: options.raw ? { 'Content-Type': 'application/octet-stream' } : body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: options.raw ?? (body !== undefined ? JSON.stringify(body) : undefined),
    });
    const data = await response.json();
    if (!response.ok && !(options.allow503 && response.status === 503)) throw new ApiError(data.error?.code ?? 'REQUEST_FAILED', response.status);
    return data as T;
  } catch (error) {
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    if (timeout) throw new ApiError('TIMEOUT');
    if (error instanceof ApiError) throw error;
    throw new ApiError('OFFLINE');
  } finally { clearTimeout(timer); signal?.removeEventListener('abort', cancel); }
}
/** Masked copy of the original file. Body: 4-byte big-endian header length, JSON header, file bytes. */
async function exportFile(file: Blob, header: unknown, signal?: AbortSignal): Promise<Blob> {
  const json = new TextEncoder().encode(JSON.stringify(header));
  const size = new Uint8Array(4); new DataView(size.buffer).setUint32(0, json.length);
  let response: Response;
  try {
    response = await fetch('/api/v1/export', { method: 'POST', signal, cache: 'no-store', headers: { 'Content-Type': 'application/octet-stream' }, body: new Blob([size, json, file]) });
  } catch (error) {
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    throw new ApiError('OFFLINE');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(data.error?.code ?? 'REQUEST_FAILED', response.status);
  }
  return response.blob();
}
export type Draft = { start: number; end: number; label: Label; detectors: string[] };
export const api = {
  health: (signal?: AbortSignal) => request<Health>('health', undefined, signal, { allow503: true }),
  examples: (signal?: AbortSignal) => request<Example[]>('examples', undefined, signal),
  evaluation: (signal?: AbortSignal) => request<EvaluationData>('evaluation', undefined, signal),
  extract: (file: Blob, signal?: AbortSignal) => request<Extracted>('extract', undefined, signal, { raw: file }),
  analyze: (text: string, sensitivity: Sensitivity = 'balanced', signal?: AbortSignal) => request<Analysis>('analyze', { text, mode: 'hybrid', sensitivity }, signal),
  render: (text: string, analysis: Analysis, selected: Set<string>, signal?: AbortSignal, style: MaskStyle = 'placeholder') => request<Preview>('render', { text, document_hash: analysis.document_hash, spans: analysis.spans.map(({ id, start, end, label }: Entity) => ({ id, start, end, label })), selected_ids: [...selected], style }, signal),
  exportFile: (file: Blob, text: string, analysis: Analysis, selected: Set<string>, style: MaskStyle, signal?: AbortSignal) => exportFile(file, { text, document_hash: analysis.document_hash, spans: analysis.spans.map(({ id, start, end, label }: Entity) => ({ id, start, end, label })), selected_ids: [...selected], style }, signal),
  annotate: (text: string, documentHash: string, spans: Draft[], signal?: AbortSignal) => request<{ document_hash: string; spans: Entity[] }>('annotate', { text, document_hash: documentHash, spans }, signal),
};
