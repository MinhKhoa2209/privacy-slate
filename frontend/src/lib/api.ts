import type { Analysis, Entity, EvaluationData, Example, Extracted, Health, Label, MaskStyle, Preview, Sensitivity } from './types';

export class ApiError extends Error {
  constructor(public code: string, public status = 0) { super(code); }
}
const messages: Record<string, string> = {
  OFFLINE: 'Không kết nối được tới máy chủ cục bộ. Hãy kiểm tra cửa sổ server rồi thử lại.',
  TIMEOUT: 'Xử lý lâu hơn dự kiến. Hãy thử lại hoặc chia nhỏ tài liệu.',
  NER_CHECKPOINT_NOT_READY: 'Model chưa sẵn sàng. Hãy kiểm tra checkpoint rồi khởi động lại server.',
  DOCUMENT_CHANGED: 'Nội dung đã thay đổi. Hãy phát hiện lại.',
  TOO_MANY_ENTITIES: 'Có quá nhiều vùng (trên 5.000). Hãy chia nhỏ tài liệu.',
  PAYLOAD_TOO_LARGE: 'Nội dung vượt giới hạn gửi lên.',
  INVALID_OR_OVERLAPPING_SPANS: 'Vùng mới chồng lên một vùng đã có. Hãy xóa vùng cũ trước.',
  EMPTY_SPAN: 'Vùng được chọn chỉ có khoảng trắng.',
  INVALID_REQUEST: 'Nội dung không hợp lệ (tối đa 200.000 ký tự, không chỉ có khoảng trắng).',
  EMPTY_FILE: 'Tệp trống.',
  FILE_TOO_LARGE: 'Tệp lớn hơn 10 MB.',
  TOO_MANY_PAGES: 'Tài liệu có hơn 50 trang. Hãy tách thành nhiều tệp.',
  TOO_MANY_CHARACTERS: 'Văn bản trích xuất dài hơn 200.000 ký tự. Hãy tách tài liệu.',
  PASSWORD_PROTECTED: 'Tệp có mật khẩu. Hãy mở khóa rồi tải lại.',
  NO_TEXT_LAYER: 'PDF này không có lớp chữ (bản scan) và máy chưa cài Tesseract OCR. Xem hướng dẫn cài OCR trong docs/user_guide.md.',
  TRACKED_CHANGES: 'Tệp DOCX còn “Track changes”. Hãy chấp nhận hoặc từ chối mọi thay đổi trong Word rồi tải lại.',
  HAS_COMMENTS: 'Tệp DOCX có bình luận. Hãy xóa bình luận trong Word rồi tải lại.',
  EXPORT_INCOMPLETE: 'Không che được hết các vùng trong tệp gốc. Hãy dùng bản .txt đã che.',
  FILE_DOES_NOT_MATCH_TEXT: 'Văn bản đã được sửa sau khi tải tệp, nên không xuất lại được tệp gốc. Hãy dùng bản .txt đã che.',
  EXPORT_NEEDS_TEXT_LAYER: 'Bản scan đọc bằng OCR chỉ xuất được dạng .txt.',
  EXPORT_NEEDS_DOCX_OR_PDF: 'Chỉ xuất lại được tệp DOCX hoặc PDF.',
  NOTHING_SELECTED: 'Chưa chọn vùng nào để che.',
  CORRUPTED: 'Không đọc được tệp. Tệp có thể bị hỏng.',
  LEGACY_DOC: 'Định dạng .doc cũ chưa được hỗ trợ. Hãy lưu lại thành .docx.',
  UNSUPPORTED_TYPE: 'Chỉ hỗ trợ TXT, DOCX và PDF có chữ.',
  UNSUPPORTED_ENCODING: 'Tệp TXT không phải UTF-8 hoặc UTF-16. Hãy lưu lại với mã hóa UTF-8.',
};
export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Không hoàn tất được yêu cầu. Nội dung vẫn được giữ nguyên để thử lại.';
  return messages[error.code] ?? 'Không hoàn tất được yêu cầu. Nội dung vẫn được giữ nguyên để thử lại.';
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
