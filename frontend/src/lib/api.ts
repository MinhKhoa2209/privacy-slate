import type { Analysis, Entity, Evaluation, EvaluationV3, Example, Health, Label, MaskStyle, Preview, Sensitivity } from './types';

export class ApiError extends Error {
  constructor(public code: string, public status = 0) { super(code); }
}
export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Không thể hoàn tất yêu cầu. Nội dung của bạn vẫn được giữ lại để thử lại.';
  const messages: Record<string, string> = {
    OFFLINE: 'Chưa kết nối được backend. Hãy kiểm tra server ở cổng 8000 rồi thử lại.',
    TIMEOUT: 'Yêu cầu mất nhiều thời gian hơn dự kiến. Hãy thử lại với đoạn văn ngắn hơn.',
    NER_CHECKPOINT_NOT_READY: 'Model NER chưa sẵn sàng. Hãy kiểm tra checkpoint và khởi động lại backend.',
    DOCUMENT_CHANGED: 'Nội dung đã thay đổi. Hãy phát hiện lại trước khi tạo bản che.',
    TOO_MANY_ENTITIES: 'Có hơn 500 vị trí được phát hiện. Hãy chia văn bản thành các đoạn nhỏ hơn.',
    PAYLOAD_TOO_LARGE: 'Nội dung gửi lên vượt giới hạn. Hãy dùng một đoạn văn ngắn hơn.',
    INVALID_OR_OVERLAPPING_SPANS: 'Vùng mới chồng lên một vùng đã có. Hãy xóa vùng cũ trước khi đánh dấu lại.',
    EMPTY_SPAN: 'Vùng được chọn chỉ có khoảng trắng.',
    INVALID_REQUEST: 'Nội dung không hợp lệ. Giới hạn là 10.000 ký tự và văn bản không được chỉ gồm khoảng trắng.',
  };
  return messages[error.code] ?? 'Không thể hoàn tất yêu cầu. Hãy thử lại; nội dung của bạn vẫn được giữ nguyên.';
}

async function request<T>(path: string, body?: unknown, signal?: AbortSignal, allow503 = false): Promise<T> {
  const controller = new AbortController();
  let timeout = false;
  const cancel = () => controller.abort();
  if (signal?.aborted) controller.abort();
  signal?.addEventListener('abort', cancel, { once: true });
  const timer = setTimeout(() => { timeout = true; controller.abort(); }, 40000);
  try {
    const response = await fetch(`/api/v1/${path}`, { method: body === undefined ? 'GET' : 'POST', headers: body === undefined ? undefined : { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body), signal: controller.signal, cache: 'no-store' });
    const data = await response.json();
    if (!response.ok && !(allow503 && response.status === 503)) throw new ApiError(data.error?.code ?? 'REQUEST_FAILED', response.status);
    return data as T;
  } catch (error) {
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    if (timeout) throw new ApiError('TIMEOUT');
    if (error instanceof ApiError) throw error;
    throw new ApiError('OFFLINE');
  } finally { clearTimeout(timer); signal?.removeEventListener('abort', cancel); }
}
export const api = {
  health: (signal?: AbortSignal) => request<Health>('health', undefined, signal, true),
  examples: (signal?: AbortSignal) => request<Example[]>('examples', undefined, signal),
  evaluation: (signal?: AbortSignal) => request<Evaluation>('evaluation', undefined, signal),
  evaluationV3: (signal?: AbortSignal) => request<EvaluationV3>('evaluation/v3', undefined, signal),
  analyze: (text: string, sensitivity: Sensitivity = 'balanced', signal?: AbortSignal) => request<Analysis>('analyze', { text, mode: 'hybrid', sensitivity }, signal),
  render: (text: string, analysis: Analysis, selected: Set<string>, signal?: AbortSignal, style: MaskStyle = 'placeholder') => request<Preview>('render', { text, document_hash: analysis.document_hash, spans: analysis.spans.map(({ id, start, end, label }: Entity) => ({ id, start, end, label })), selected_ids: [...selected], style }, signal),
  annotate: (text: string, documentHash: string, spans: { start: number; end: number; label: Label; detectors: string[] }[], signal?: AbortSignal) => request<{ document_hash: string; spans: Entity[] }>('annotate', { text, document_hash: documentHash, spans }, signal),
};
