> Rà soát v2 ngày 03/12/2026; test và hình được cập nhật cho policy v2.

# Kiểm chứng frontend và tích hợp Privacy Slate

Ngày kiểm tra: 02/12/2026. Model thật: `ner-6e39eb3b0f24`. Chạy local trên Windows, Node 22.23.4, Python của `.venv` và Chromium do Playwright quản lý. Không triển khai public.

## Kết quả

| Nhóm kiểm tra | Kết quả | Artifact |
|---|---|---|
| Backend pytest | 48/48 đạt (gồm production SPA và freshness) | `backend-tests.xml` |
| Frontend Vitest | 7/7 đạt | `frontend-unit.json` |
| Browser Playwright | 9/9 đạt, không skip/flaky | `frontend-e2e.json` |
| TypeScript + Vite build | Đạt | `frontend/dist/` (bỏ khỏi Git) |
| Uvicorn qua HTTP thật | Health 200, hybrid/render 200 | `backend_verification.json` |
| Production CPU / ngoài loopback bị chặn | 1/1 browser test đạt | `production-offline-e2e.json` |

Workspace hoạt động: nhập/ví dụ → phân tích hybrid → highlight → chọn nhóm hoặc từng occurrence → preview mới → copy/TXT. Cùng chuỗi giữ cùng placeholder; placeholder đã có sẵn không bị trùng số. Đổi input lập tức bỏ kết quả cũ. Đổi lựa chọn hủy request render cũ và vô hiệu copy đến khi có preview mới. Điều hướng giữa hai trang giữ phiên làm việc trong memory; Reset xóa trạng thái app.

Evaluation đọc số liệu backend, không hardcode metric. Hiển thị rõ NER F1 93,66% và hybrid v2 94,07% trên holdout mới, nguồn/revision/license dataset, train/validation/test, checkpoint, đường học, ví dụ lỗi và giới hạn. Không có report thì hiển thị chưa đánh giá; report không khớp model được đánh dấu stale.

## Những ca đã kiểm chứng

- Emoji trước entity, ký tự ngoài BMP, combining accent, Unicode code point → UTF-16; highlight đúng boundary.
- CRLF đưa từ ví dụ đi nguyên vẹn qua API và TXT; phần ngoài span được chọn không thay đổi.
- Email lặp lại: chỉ bỏ chọn một occurrence, occurrence khác vẫn che; số placeholder ổn định.
- Placeholder `[EMAIL_1]` sẵn có khiến email mới dùng `[EMAIL_2]`.
- Clipboard nhận đúng output, không kèm raw text/mapping. Khi clipboard bị từ chối, có hướng dẫn chọn/copy thủ công và không báo thành công giả.
- Empty/whitespace, vượt 10.000 code point, không phát hiện entity, 503 chưa có model, 500 request thất bại.
- Response phân tích/render cũ đến sau khi đổi text/checkbox không ghi đè trạng thái mới.
- Bàn phím: skip link, Enter để phân tích, Space để đổi checkbox.
- Mobile 390 × 844: không tràn ngang toàn trang, thứ tự input → review → preview. Bảng dài tự scroll bên trong.
- React hiển thị chuỗi HTML như text, không thực thi markup từ input.

Test end-to-end happy path dùng checkpoint và API thật. Các test lỗi chủ động mock response để tái hiện 503/500, thiếu artifact và response chậm; không gọi đó là kết quả chất lượng model. Tất cả nội dung test/screenshot là synthetic, không phải văn bản người dùng.

## Sửa lỗi tìm được trong quá trình tích hợp

Middleware body-limit từng giả lập `http.disconnect` ngay sau request body, khiến `FileResponse` dừng stream trước khi gửi đủ PNG. Đã chuyển sang chờ disconnect thật, thêm regression test cho body ảnh, và kiểm tra biểu đồ tải đủ qua Vite proxy trong browser.

Clipboard Windows có thể chuẩn hóa LF thành CRLF khi đọc lại từ OS. Unit test xác nhận chuỗi app gửi `writeText` nguyên vẹn; E2E so sánh clipboard với chuẩn hóa line ending riêng. File TXT được so sánh byte UTF-8 chính xác. Browser textarea cũng có thể chuẩn hóa newline từ thao tác nhập; offsets bám theo text thực tế được gửi backend.

## Ảnh giao diện đã kiểm tra

- [Workspace desktop](../../reports/screenshots/workspace-desktop.png)
- [Workspace mobile](../../reports/screenshots/workspace-mobile.png)
- [Workspace chưa nhập](../../reports/screenshots/workspace-empty.png)
- [Evaluation desktop](../../reports/screenshots/evaluation-desktop.png)

## Chạy lại

Chạy ứng dụng từ root: `.\.venv\Scripts\python.exe backend\scripts\run_app.py --open`. Trong frontend: `npm test`, `npm run build`, `npm run test:e2e` (cần `npx playwright install chromium` lần đầu). Backend: `.\.venv\Scripts\python.exe -m pytest` từ root.

E2E tự khởi động server khi cổng chưa có dịch vụ; khi có server dev của dự án, tái sử dụng để kiểm tra. Helper chạy app chỉ dừng process tree do chính nó tạo, không tự tắt process đang giữ cổng của người dùng.

Helper đã được chạy thử thực tế: Workspace/health/PNG qua Vite proxy trả 200, body PNG trùng checksum file gốc. Sau Ctrl+C, đã xác nhận cổng 8000 và 5173 không còn listener do phiên preview tạo. Tóm tắt máy đọc được: `frontend_integration.json`.

## Giới hạn

Đợt chốt MVP còn có parity CPU/GPU 1.004/1.004 và đo latency; xem `final_verification.json`, `cpu_gpu_parity.json`, `latency.md`. Production phục vụ React build bằng Python, không cần Node lúc demo.

Chỉ kiểm thử browser Chromium trên máy này, chưa tuyên bố đã kiểm tra Firefox/Safari hoặc thiết bị vật lý. Chưa có đăng nhập, database, lưu lịch sử hay public hosting; đó không phải phạm vi demo local hiện tại. Không lưu input vào localStorage/sessionStorage, không gửi vào dịch vụ AI ngoài. Sai sót NER/regex được giữ nguyên theo benchmark, chưa dùng lỗi test để chỉnh model/rule.
