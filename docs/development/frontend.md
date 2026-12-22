# Frontend

React 19 + TypeScript + Vite, giao diện tiếng Việt, hai trang: `/workspace` (Rà soát) và `/evaluation` (Đánh giá). Không có framework CSS: token màu, chữ và khoảng cách nằm ở đầu `src/styles/app.css`. Font Be Vietnam Pro và IBM Plex Mono được đóng gói qua Fontsource, nên ứng dụng không tải gì từ Internet.

Chạy riêng giao diện: `npm run dev` (backend cần chạy ở cổng 8000; Vite proxy `/api`). `npm run build` kiểm tra kiểu và build ra `dist/`, backend phục vụ thư mục này khi chạy `run_app.py --production`.

| Thư mục | Nội dung |
|---|---|
| `src/app/useWorkspace.ts` | Toàn bộ trạng thái phiên: văn bản hoặc tệp, giai đoạn (`empty`, `editing`, `extracting`, `checking`, `analyzing`, `reviewing`), kết quả, lựa chọn, bản che. Giữ vùng tự đánh dấu, vùng đã xóa và vùng bỏ chọn khi đổi độ nhạy. |
| `src/pages/Workspace.tsx` | Thanh tài liệu, dòng trạng thái, khung văn bản (dán, kéo thả, kiểm tra bản trích xuất, rà soát, đã che) và cột phải. |
| `src/components/DocumentView.tsx` | Văn bản gốc với vùng đánh dấu; phím J/K, Space, Delete, M. |
| `src/components/Inspector.tsx` | Danh sách vùng theo loại và giá trị, vị trí trang/đoạn, cách che, xuất kết quả. |
| `src/pages/Evaluation.tsx` | Báo cáo hiện hành theo tập và độ nhạy, lịch sử v2/v3, chi tiết thu gọn. |
| `src/lib/` | API client, kiểu dữ liệu, tên hiển thị tiếng Việt, đổi offset code point ↔ UTF-16. |

Nguyên tắc:

- Màu thực thể luôn đi kèm tên loại, không dùng màu làm tín hiệu duy nhất.
- Mỗi thay đổi văn bản hoặc tệp tăng `generation` và hủy request cũ, nên kết quả cũ không thể hiện lại. Không dùng localStorage hay sessionStorage.
- Render chỉ gửi `id/start/end/label` của toàn bộ vùng cùng `selected_ids`; ID và placeholder luôn do backend cấp.
- Với tệp, giao diện luôn ghi rõ bản che là văn bản trích xuất và tệp gốc không bị sửa.

Kiểm thử từ thư mục `frontend`:

```powershell
npm test                      # Vitest: vòng đời request, giữ lựa chọn khi đổi độ nhạy, tải tệp, DocumentView
npx playwright install chromium
npm run test:e2e              # Playwright với model thật: tiếng Việt, tiếng Anh, DOCX/PDF, trang Đánh giá, ảnh chụp báo cáo
```

Playwright tự khởi động backend và Vite nếu chưa chạy, và lưu ảnh chụp vào `reports/screenshots/`.
