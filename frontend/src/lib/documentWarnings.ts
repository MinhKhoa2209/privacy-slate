export function documentWarning(warning: string): string {
  if (warning.startsWith('EMPTY_PAGES:'))
    return `Trang ${warning.split(':')[1].replaceAll(',', ', ')} không có chữ. Nội dung trong ảnh ở những trang này chưa được kiểm tra.`;
  const messages: Record<string, string> = {
    DIACRITICS_DETACHED:
      'Dấu tiếng Việt bị tách rời khỏi chữ trong PDF. Hãy so lại bản gốc hoặc dùng DOCX nếu có.',
    GARBLED_TEXT:
      'Bản trích xuất có ký tự không đọc được. Hãy kiểm tra nội dung trước khi tiếp tục.',
    TEXT_BOXES_SKIPPED:
      'Nội dung trong text box chưa được kiểm tra. Khi xuất DOCX, các giá trị đã chọn vẫn được thay trong text box.',
    OCR_USED:
      'Tài liệu được đọc bằng OCR. Chữ có thể bị nhận sai; hãy đối chiếu bản gốc. Hiện chỉ xuất được văn bản TXT.',
    OCR_NO_VIETNAMESE: 'OCR trên máy chưa có gói tiếng Việt. Chữ có dấu có thể bị đọc sai.',
    PARTIAL_MASK_KEEPS_FRAGMENTS:
      'Che một phần vẫn để lộ một phần giá trị gốc. Hãy cân nhắc trước khi chia sẻ.',
    SURROGATES_ARE_FAKE_VALUES: 'Bản đã che dùng giá trị giả. Hãy ghi rõ dữ liệu đã được thay thế.',
    DETECTED_ENTITIES_RETAINED_BY_SELECTION:
      'Một số vùng đã phát hiện đang được giữ nguyên trong bản đã che.',
    NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE:
      'Chưa tìm thấy loại thông tin được hỗ trợ. Hãy đọc lại và đánh dấu thủ công phần bị sót.',
    OVERLAPPING_CANDIDATES_RESOLVED:
      'Một số vùng phát hiện chồng nhau; hệ thống đã chọn ranh giới ưu tiên. Hãy kiểm tra lại các vùng được đánh dấu.',
    REGEX_DIAGNOSTIC_ONLY_PERSON_NOT_ANALYZED:
      'Lần phân tích này chỉ dùng quy tắc chẩn đoán, chưa phân tích đầy đủ tên người.',
  };
  return (
    messages[warning] ??
    'Có lưu ý từ bộ xử lý. Hãy đối chiếu bản trích xuất và đọc lại nội dung trước khi chia sẻ.'
  );
}
