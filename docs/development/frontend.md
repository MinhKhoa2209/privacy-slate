# Privacy Slate — frontend

Đã có hai trang chạy được, UI tiếng Việt và phân tích văn bản tiếng Anh: `/workspace` và `/evaluation`. Stack React, TypeScript, Vite, React Router, Tailwind/CSS variables, Lucide. Dependency được khóa trong `package-lock.json`; Node 22.12+ trong nhánh 22 hoặc 24.x tương thích Vitest 5. Build sẵn có thể được Python phục vụ bằng `run_app.py --production --open`, không cần Node trong lúc demo.

Từ thư mục dự án, chạy cả frontend và backend:

```powershell
.\.venv\Scripts\python.exe backend\scripts\run_app.py --open
```

Nếu mới tải source, chạy `npm ci` trong `frontend` trước. Helper không tự cài thư viện hoặc training model; Ctrl+C dừng hai process tree do chính helper tạo. App ở `http://127.0.0.1:5173/workspace`.

Chạy frontend riêng trong thư mục này: `npm run dev`, backend cần ở cổng 8000. `npm run build` kiểm tra TypeScript và build; `npm run preview` phục vụ build ở cổng 4173 với cùng API proxy. Không đưa frontend này lên hosting công khai bằng cách copy dist mà thiếu reverse proxy/backend phù hợp.

Workspace hỗ trợ nhập/ví dụ, highlight, nhóm entity, chọn từng occurrence, preview từ API render, copy/TXT và Reset. Đổi input hủy kết quả cũ; đổi checkbox hủy preview cũ và chặn copy đến khi response mới hoàn tất. Nội dung vẫn giữ trong memory khi chuyển giữa hai trang, không lưu xuống localStorage/sessionStorage.

Evaluation đọc metrics, training history, nguồn dataset và ví dụ lỗi từ API. Thiếu/stale report được hiển thị rõ, không điền số minh họa. Biểu đồ PNG do pipeline training tạo và backend phục vụ qua whitelist tên file.

| Thư mục | Trách nhiệm khi triển khai |
|---|---|
| `src/app/` | App shell, routing Workspace/Evaluation, trạng thái model |
| `src/pages/` | Hai trang Workspace và Evaluation |
| `src/components/` | Nhập văn bản, highlight entity, chọn vị trí che, preview/copy |
| `src/lib/` | API client và chuyển offset code point ↔ UTF-16 |
| `src/styles/` | Token giao diện, responsive và accessibility |
| `public/` | Tài nguyên tĩnh |
| `tests/` | Kiểm tra offsets và luồng demo |

Vite proxy `/api` đến `http://127.0.0.1:8000`; frontend không cần cấu hình API key hoặc gọi dịch vụ ngoài. Contract giải thích trong `docs/api.md`.

Với render, chỉ gửi `id/start/end/label` của toàn bộ spans cùng `selected_ids`. Không gửi lại metadata `placeholder/detectors/confidence` trong từng span vì schema chủ động từ chối field thừa.

Không lưu văn bản vào localStorage. Khi nội dung thay đổi, hủy kết quả cũ theo document hash. Hiển thị trạng thái chưa có model khi health 503; không tự chuyển sang regex rồi trình bày như hybrid.

Kiểm thử từ thư mục frontend:

```powershell
npm test
npx playwright install chromium
npm run test:e2e
```

Playwright khởi động backend/frontend nếu chưa có server, dùng checkpoint thật cho happy path và dữ liệu synthetic. Fault injection chỉ dành cho các ca 503/500, stale response và thiếu report. Không lưu trace hoặc payload người dùng. Các screenshot trong `reports/screenshots/` chỉ chứa ví dụ synthetic.

Clipboard Windows có thể đổi LF thành CRLF khi đọc lại từ OS. App gửi nguyên chuỗi output vào `writeText`; TXT giữ đúng UTF-8 và line endings của output từ backend. Browser textarea có thể chuẩn hóa newline từ thao tác nhập/paste; offsets luôn bám theo chính text đã gửi API.
