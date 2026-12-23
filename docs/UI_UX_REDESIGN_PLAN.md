# Privacy Slate — Kế hoạch thiết kế lại UI/UX

Trạng thái: đã triển khai luồng UI/UX đơn tài liệu; kết quả kiểm chứng và phạm vi bàn giao ở mục 13. Các mục 1–12 giữ lại phân tích và quyết định thiết kế làm cơ sở đối chiếu. Ứng dụng: `http://127.0.0.1:8000/workspace`.

**Phản hồi sau triển khai:** người dùng chưa hài lòng với layout, màu và font. Định hướng thị giác đang được đề xuất lại ở mục 14; các kiểm thử tại mục 13 xác nhận hành vi, không xác nhận thiết kế đã được người dùng chấp nhận.

## 1. Kết luận thiết kế

Privacy Slate cần một không gian đọc và rà soát tài liệu rõ ràng, dễ chịu. Hiện tại giao diện ghép ô nhập, hướng dẫn, danh sách thực thể và công cụ xuất vào cùng một màn hình, nhưng chưa tổ chức chúng theo việc người dùng đang làm. Thay màu hoặc thêm bo góc riêng lẻ sẽ không giải quyết được vấn đề này.

Hướng đề xuất: **nền xám lạnh rất nhạt, bề mặt trắng, chữ trung tính, xanh dương làm màu hành động; tài liệu là vùng chính, công cụ chỉ xuất hiện đúng lúc**. Tổ chức theo ba giai đoạn: **Nhập tài liệu → Rà soát → Xuất bản đã che**. Đây là các trạng thái liên thông trong cùng phiên, người dùng có thể quay lại; không tạo thêm các bước xác nhận máy móc.

React, Vite và API hiện tại là nền khởi điểm. **Người dùng cho phép chủ động cài thêm thư viện và thay đổi cách xây dựng frontend khi cần để đạt chất lượng UI/UX tốt nhất trong phạm vi sản phẩm.** Không coi việc giữ CSS thuần hoặc hạn chế dependency là mục tiêu cao hơn chất lượng trải nghiệm. Tập trung vào phân cấp thị giác, cách đọc tài liệu, hành vi trạng thái và chất lượng nội dung tiếng Việt.

## 2. Phạm vi kiểm tra và mức độ chắc chắn

Đã đọc toàn bộ `frontend/src`: app shell, workspace, document view, inspector, evaluation, state hook, API/types/offsets, CSS và cấu hình font; đọc kiểm thử E2E hiện có và phần backend liên quan đến báo cáo, đọc/xuất tài liệu.

Đã thao tác trực tiếp: màn hình trống; ví dụ tiếng Việt; phát hiện tám vùng; chuyển Gốc/Đã che; chuyển trang rồi quay lại; bảng vùng trên điện thoại; trang Đánh giá và chọn tập tiếng Việt; tải fixture DOCX, kiểm tra bản trích xuất, phân tích và quan sát lựa chọn xuất DOCX; tải PDF có mật khẩu và xác nhận thông báo lỗi. Đã đo tràn ngang tại viewport 390 × 844.

Chưa thực hiện trong lượt đánh giá này: tải xuống rồi kiểm tra cấu trúc file đầu ra, chạy OCR thực tế, đo hiệu năng tài liệu lớn, kiểm tra mọi trình duyệt hoặc nghiên cứu với người dùng thật. Kiểm thử sẵn có bao phủ một số thao tác này, nhưng không thay thế bằng chứng quan sát mới. Các hướng mỹ thuật bên dưới là đề xuất cần thử bằng mockup.

Trạng thái repo khi đọc: nhánh `feat/v4.2-names-test-v3`, HEAD `bbb3e6c`; `docs/HANDOFF.md` là file chưa được git theo dõi. Không đổi nhánh, pull, build lại app hay sửa sản phẩm trong lượt lập kế hoạch này. HANDOFF nhắc `ux_ui_rework_plan.md`, nhưng không tìm thấy file đó trong checkout hiện tại; không giả định đã đọc whiteboard hoặc kế hoạch cũ trên Claude.

## 3. Các vấn đề cụ thể

| Ưu tiên | Quan sát / bằng chứng | Ảnh hưởng | Quyết định đề xuất |
|---|---|---|---|
| P0 | `Workspace.tsx:74`: khi đang ở tab Đã che nhưng `preview` rỗng, nhánh render quay về `DocumentView` gốc. Hook xóa preview mỗi lần cập nhật cách che/lựa chọn. Đã xác nhận đường đi trong code; chưa bắt được khung hình chuyển tiếp. | Có thể hiện nội dung gốc dưới tab Đã che trong lúc tạo lại preview. | Tách rõ trạng thái preview đang cập nhật/lỗi/sẵn sàng; không fallback sang tài liệu gốc. |
| P0 | Workspace và mục Giới hạn của Evaluation ghi chưa nhận diện địa chỉ; ví dụ trực tiếp đã phát hiện địa chỉ. | Nội dung hướng dẫn mâu thuẫn với khả năng hệ thống. | Chuẩn hóa thông tin khả năng theo `supported_types`, kết hợp nội dung giới hạn được quản lý tập trung. |
| P1 | Thanh trên đặt độ nhạy, Phát hiện lại, Tải tệp, Xóa phiên ngang hàng. | Người dùng phải tự tìm hành động tiếp theo; thao tác thay tài liệu lẫn với thao tác rà soát. | Một CTA chính theo giai đoạn; độ nhạy ở phần thiết lập; thay/xóa tài liệu trong menu tài liệu. |
| P1 | Màn hình trống là ô trắng lớn cạnh đoạn hướng dẫn dài và năm liên kết ví dụ. | Điểm bắt đầu yếu, bố cục giống biểu mẫu chưa hoàn thiện. | Màn hình nhập có tiêu đề rõ, hai cách nhập và một ví dụ dễ thấy. |
| P1 | `app.css:7,92,109,117`: UI 15px, nhãn nội tuyến 10px viết hoa, nhiều thông tin 12–13px; Be Vietnam Pro phủ cả UI lẫn tài liệu. | Nhiều chi tiết nhỏ cạnh chữ đậm tạo cảm giác vụn; nhãn chen vào câu làm đọc mệt. | Thử font trung tính, giảm số mức chữ và độ đậm; bỏ nhãn lặp trên mọi vùng. |
| P1 | Nền ngà, đường viền ấm, nút xanh rêu, tab đen, nhiều màu thực thể và checkbox xanh mặc định. | Các vai trò màu chưa đồng bộ; tổng thể thiếu một hệ thị giác thống nhất. | Nền trung tính lạnh, một màu hành động, màu thực thể nhẹ và có quy ước riêng. |
| P1 | Inspector 380px chứa checkbox, giá trị, placeholder, số lần xuất hiện, ngữ cảnh, nguồn, kiểu che và nhiều nút tải. | Mỗi dòng cạnh tranh diện tích; giá trị dài bị cắt; phần rà soát và phần xuất lẫn nhau. | Dòng thực thể hai tầng; chi tiết mở theo lựa chọn; chuyển thiết lập xuất sang giai đoạn Xuất. |
| P1 | Tại 390px, `body.scrollWidth` và `documentElement.scrollWidth` của Evaluation là **494px**; block rộng khoảng 482px, bảng khoảng 449px. | Cả trang bị tràn ngang. | Sửa min-width của grid children, ngắt chuỗi dài, chuyển bộ chọn; chỉ bảng có vùng cuộn ngang riêng. |
| P1 | Mobile inspector luôn giữ phần cách che và xuất; mở rộng lên đến 78vh. | Công cụ xuất chiếm diện tích đang cần để đọc và rà soát. | Thanh đáy gọn; danh sách vùng là panel riêng; cấu hình xuất chỉ xuất hiện khi cần. |
| P1 | Bước kiểm tra tệp đồng thời có Phát hiện ở thanh trên và Phân tích trong khối kiểm tra. | Hai CTA cho cùng một hành động, từ ngữ thiếu nhất quán. | Dùng một nút “Tìm thông tin nhạy cảm” tại cùng vị trí hành động. |
| P1 | Chọn tệp mới gọi invalidate trước khi biết tệp có đọc được hay không; thử PDF khóa đã đưa phiên về ô nhập trống. | Một lần chọn nhầm tệp có thể làm mất ngữ cảnh làm việc trước đó. | Đọc tệp mới vào trạng thái tạm; chỉ thay tài liệu đang làm khi trích xuất thành công. |
| P2 | Sau phát hiện không có nút rõ để sửa lại văn bản dán; giao diện đổi thành vùng đọc. | Sửa lỗi nhập đơn giản trở nên khó tìm. | Thêm “Sửa văn bản”, báo rõ sẽ cần phân tích lại; tránh mất quyết định âm thầm. |
| P2 | Placeholder như `[PERSON_1]` và nguồn model/quy tắc luôn chen vào danh sách; hướng dẫn phím tắt dài nằm trên tài liệu. | Thông tin kỹ thuật lấn nội dung cần quyết định. | Placeholder ở chi tiết/cách che; nguồn ở disclosure; phím tắt qua nút trợ giúp. |
| P2 | Evaluation trộn báo cáo hiện tại, năm tập dữ liệu, so sánh v2/v3 và thí nghiệm trong một trục dọc. | Khó biết số nào thuộc hệ thống và tập dữ liệu nào. | Tách Kết quả hiện tại, Lịch sử, Phương pháp trong cùng trang Đánh giá. |
| P2 | HANDOFF nói test v3 nay đã xem; report vẫn có `independent: true` cho VI/mixed v3. | Dễ nhầm “độc lập khi đánh giá v4.2” với “còn chưa xem để dùng cho lần phát triển sau”. | Hiển thị hai khái niệm riêng, giữ nguyên sự kiện đánh giá lịch sử; làm rõ metadata trước khi đổi schema. |

Nhận xét về font và màu là đánh giá thiết kế, không phải kết quả thử nghiệm người dùng. Các lỗi tràn ngang, nội dung lỗi thời và nhánh render ở trên có bằng chứng cụ thể.

## 4. Những phần nên giữ

- Một phiên làm việc trong RAM; giữ tài liệu khi chuyển Workspace/Đánh giá; không thêm lịch sử mặc định.
- Rà soát từng lần xuất hiện và theo nhóm; chọn thực thể liên kết với vị trí trong tài liệu.
- Tự đánh dấu vùng bị sót; tách “giữ nguyên” khỏi “nhận diện nhầm”.
- Unicode code point offsets, kiểm tra document hash, hủy request và loại bỏ kết quả đến muộn.
- Quyết định thủ công được giữ khi đổi độ nhạy trên cùng nội dung.
- Kiểm tra bản trích xuất trước phân tích; thông báo trang không đọc được, OCR và giới hạn xuất.
- Báo cáo chỉ hiển thị khi khớp engine; kết quả riêng theo ngôn ngữ và tập dữ liệu.
- Font phục vụ cục bộ, khả năng dùng bàn phím, reduced motion, bộ kiểm thử hiện có.

## 5. Ba hướng mỹ thuật để cân nhắc

| Hướng | Bố cục và cảm giác | Điểm mạnh | Đánh đổi |
|---|---|---|---|
| A — Công cụ rà soát tài liệu | Nền xám lạnh, trang tài liệu trắng, thanh công cụ mỏng, inspector bên phải, xanh dương làm điểm nhấn. | Phù hợp đọc và chỉnh tài liệu lâu; dễ mở rộng mà giữ trọng tâm. | Cần làm typography và khoảng cách cẩn thận để tránh cảm giác công cụ quản trị khô. |
| B — Quy trình hướng dẫn | Một cột, mỗi giai đoạn tập trung một nhiệm vụ, nội dung giải thích ngắn. | Dễ bắt đầu cho người dùng lần đầu và trên điện thoại. | Nếu dùng cho toàn bộ desktop sẽ chậm với người cần rà nhiều vùng. |
| C — Bàn làm việc chuyên sâu | Ba vùng: điều hướng tài liệu, tài liệu, thực thể; mật độ cao, phím tắt rõ. | Hợp với nhiều tài liệu và người dùng chuyên nghiệp. | Hiện app xử lý một tài liệu mỗi phiên; thêm cột trái sẽ thừa và chiếm chỗ. |

**Chọn A cho desktop, dùng cách dẫn dắt của B ở màn hình nhập và trên điện thoại.** Chưa thêm thanh bên trái, dashboard, quản lý dự án hay danh sách lịch sử vì chưa phục vụ quy trình hiện tại.

## 6. Hệ màu, font và nhịp bố cục

### Màu đề xuất cho bản sáng

| Vai trò | Giá trị khởi điểm | Cách dùng |
|---|---|---|
| Canvas | `#F5F7FA` | Nền ứng dụng |
| Surface | `#FFFFFF` | Tài liệu và panel |
| Text chính | `#17212F` | Nội dung và nhãn quan trọng |
| Text phụ | `#526173` | Thông tin hỗ trợ; không dùng xám quá nhạt cho chữ cần đọc |
| Border | `#DCE3EB` | Ranh giới nhẹ; không bọc mọi cụm bằng card |
| Action | `#2563EB` | CTA và focus; hover `#1D4ED8` |
| Action soft | `#EFF6FF` | Nền trạng thái lựa chọn nhẹ |
| Success | `#16704A` | Hoàn tất thao tác, kết nối cục bộ |
| Warning | `#8A5700` | Trích xuất thiếu, che một phần, giới hạn xuất |
| Error | `#B42318` | Lỗi cần xử lý |

Đây là token khởi điểm. Kiểm tra tương phản từng cặp foreground/background ở trạng thái bình thường, hover, focus và disabled trước khi chốt. Không dùng màu border làm màu chữ. Chưa ưu tiên dark mode trong vòng đầu.

Màu thực thể: tên người tím nhẹ, email xanh dương nhẹ, điện thoại xanh ngọc nhẹ, địa chỉ cam nhẹ, nhóm định danh một màu hồng tím nhẹ. Các loại định danh phân biệt bằng tên loại trong inspector. Màu chỉ tập trung trên vùng có thông tin; không phủ cả panel. Thực thể active có đường viền và chi tiết tương ứng, không chỉ thay màu.

### Typography

Đề xuất thử **Inter** có đầy đủ tiếng Việt, đóng gói cục bộ; fallback `Segoe UI`, `system-ui`, `sans-serif`. Đối chiếu thêm **Source Sans 3** và font hiện tại trước khi chọn. Không kết luận chỉ đổi tên font sẽ sửa được toàn bộ cảm giác giao diện.

| Vai trò | Kích thước / độ đậm / line-height |
|---|---|
| Tiêu đề màn hình | 24–28px / 600 / 1.3 |
| Tiêu đề panel | 16px / 600 / 1.4 |
| UI chính, nút, danh sách | 14–15px / 400 hoặc 500 / 1.5 |
| Nội dung tài liệu | 17px desktop, 16px mobile / 400 / 1.65–1.75 |
| Metadata | 13px / 400 / 1.5 |
| Mã và placeholder | Monospace 12–13px; chỉ trong chi tiết kỹ thuật |

Không dùng chữ 10px cho thông tin cần đọc; hạn chế viết hoa và tăng letter-spacing trong tiếng Việt. Số liệu dùng tabular numerals. Khi đọc tài liệu, thử cả câu tiếng Việt dài, nhiều dấu, email, CCCD, emoji, dấu tổ hợp, nội dung Việt–Anh và xuống dòng. Kiểm tra ở zoom 100% và 200%.

Nhịp không gian: 4/8/12/16/24/32/48px. Bo góc 8px cho input/nút, 12px cho panel lớn; bóng nhẹ chỉ dành cho lớp nổi. Desktop dùng gutter 24–32px, panel cách nhau 20–24px. Nút thông thường cao khoảng 40px; vùng chạm trên điện thoại ít nhất khoảng 44px. Icon thống nhất 16–18px, stroke và vị trí căn chữ đồng nhất.

### Thư viện và bộ component

Được bổ sung thư viện trong quá trình triển khai mà không cần xin lại phép chỉ vì phát sinh dependency. Lựa chọn phải gắn với nhu cầu cụ thể, khả năng bảo trì và prototype thực tế; kiểm tra phiên bản, giấy phép, tương thích React/Vite và khả năng chạy offline trước khi cài. Trong lượt lập kế hoạch chưa cài package vào ứng dụng.

| Nhu cầu | Lựa chọn để đánh giá | Điều kiện lựa chọn |
|---|---|---|
| Menu, dialog, popover, tabs, select, checkbox, tương tác bàn phím/focus | React Aria Components hoặc Radix Primitives | Chọn một nền chính sau khi thử inspector, settings và mobile panel; tạo giao diện theo token riêng. |
| Bộ component có mã nguồn tùy chỉnh trong dự án | shadcn/ui | Có thể chọn nếu giúp triển khai mẫu thiết kế tốt hơn và chấp nhận điều chỉnh hệ styling; không giữ nguyên bố cục/template mẫu làm bản cuối. |
| Typography | Font đóng gói cục bộ qua Fontsource | So sánh tiếng Việt, cỡ chữ và nhịp dòng trên cùng màn hình trước khi thay font hiện tại. |
| Icon | Tiếp tục lucide-react hiện có | Thống nhất kích thước và stroke; bổ sung thư viện icon khác chỉ khi có nhu cầu chưa được đáp ứng. |
| Danh sách rất nhiều vùng, animation hoặc kéo thả nâng cao | Thêm thư viện chuyên dụng khi prototype/đo đạc cho thấy cần | Không để thư viện sửa DOM văn bản làm lệch offsets; không thêm hiệu ứng làm chậm đọc và rà soát. |

Cơ sở tham khảo: [React Aria](https://react-aria.adobe.com/) cung cấp component hành vi và tương tác có thể tùy biến giao diện; [Radix Primitives](https://www.radix-ui.com/primitives/docs/overview/introduction) cho phép xây bộ component từ nền tảng cấp thấp; [shadcn/ui](https://ui.shadcn.com/docs) là lựa chọn để đánh giá bộ component có thể tùy chỉnh trong dự án. Đây là các phương án, chưa phải stack đã chốt. Không cài đồng thời nhiều bộ component giải quyết cùng một chức năng nếu không có lý do rõ.

**Chất lượng bắt buộc:** thiết kế đủ các màn hình có nội dung, không chỉ màn hình trống; có nhịp khoảng cách, typography và trạng thái nhất quán; đọc tốt trên điện thoại; menu/panel hoạt động đúng bằng chuột, cảm ứng và bàn phím. Thư viện được chọn phải giúp đạt những điều này. Không nghiệm thu chỉ dựa vào việc đã dùng một bộ UI phổ biến.

## 7. Kiến trúc thông tin và wireframe

Điều hướng chính vẫn gọn: **Rà soát · Đánh giá · Trợ giúp**. Trợ giúp có thể là panel, không bắt buộc thêm route. Trạng thái ở góc phải dùng ngôn ngữ sản phẩm: “Xử lý trên máy này”; lỗi kết nối có nút thử lại. Model hash chuyển vào chi tiết hệ thống trên trang Đánh giá.

### 7.1. Nhập tài liệu

```text
Privacy Slate       Rà soát   Đánh giá                     ● Xử lý trên máy này

Kiểm tra thông tin nhạy cảm
Thêm tài liệu để tìm và rà soát thông tin trước khi chia sẻ.

                 [ Dán văn bản | Tải tài liệu ]
   ┌──────────────────────────────────────────────────────────────┐
   │ Ô nhập có nhãn / vùng kéo thả tập trung                       │
   │ Nội dung, tên tệp và giới hạn liên quan                       │
   └──────────────────────────────────────────────────────────────┘
   Độ nhạy: Cân bằng ▾                  [Tìm thông tin nhạy cảm →]

   Thử ví dụ tiếng Việt     Ví dụ khác ▾     Các loại được hỗ trợ ▾
   Nội dung chỉ dùng trong phiên này. Không lưu lịch sử.
```

Màn hình nhập khoảng 760–880px, có khoảng thở nhưng không để ô nhập trống chiếm toàn màn hình. Có nhãn nhập cố định; placeholder chỉ bổ sung. Tab Tải tài liệu hiển thị nút Chọn tệp nổi bật, tên định dạng và giới hạn. Không lặp ba điểm tải tệp cạnh nhau. Ví dụ phải được nhận biết là dữ liệu mẫu.

Sau khi đọc tệp: tên tệp, số trang/đoạn, số ký tự và preview trích xuất. Chỉ hiện cảnh báo liên quan đến tệp đó. Một CTA “Tìm thông tin nhạy cảm”; bước kiểm tra là phần của giai đoạn Nhập tài liệu.

### 7.2. Rà soát trên desktop

```text
sample.docx   2 trang · Tiếng Việt          [Thiết lập phát hiện] [Tài liệu ⋯]
1 Nhập tài liệu  ──  2 Rà soát  ──  3 Xuất

┌─ Tài liệu ─────────────────────────────┐ ┌─ Thông tin phát hiện ────────────┐
│ [Bản gốc] [Bản đã che]                 │ │ 8 vùng · 8 đang chọn che         │
│                                       │ │ Tất cả các loại ▾   Tìm giá trị  │
│ Nội dung đọc thoải mái                 │ │                                 │
│ Highlight nhẹ, không gắn nhãn          │ │ ☑ Trần Thị Bích Ngọc             │
│ viết hoa sau mọi thực thể.             │ │   Tên người · 1 lần · Trang 1    │
│                                       │ │ ☑ ngoc.tran@gmail.com            │
│ Chọn vùng → xem chi tiết bên phải      │ │   Email · 1 lần · Trang 1        │
│ Bôi đen → Đánh dấu thông tin           │ │                                 │
│                                       │ │ Chi tiết vùng đang chọn          │
└───────────────────────────────────────┘ └─────────────────────────────────┘
Giữ nguyên 0 vùng      [Hoàn tác]                  [Xem trước và xuất →]
```

Desktop rộng: tài liệu linh hoạt, inspector khoảng 340–380px. Đảm bảo phần chữ tài liệu không bị kéo thành dòng quá dài; nội dung văn xuôi hướng đến khoảng 65–85 ký tự một dòng. Giữ xuống dòng gốc; bảng và chuỗi không có khoảng trắng được xử lý riêng, không tự format làm lệch offsets.

Không dựng hai bản tài liệu song song mặc định. Tab Gốc/Đã che giữ panel ổn định. Chỉ thêm chế độ so sánh nếu thử nghiệm cho thấy cần và đủ chiều rộng.

### 7.3. Chi tiết thực thể

Mỗi dòng ưu tiên giá trị, loại, vị trí và quyết định che. Placeholder và nguồn phát hiện chỉ mở khi xem chi tiết. Giá trị dài có thể hiển thị hai dòng; xem đầy đủ bằng thao tác rõ ràng, không bắt buộc hover.

Chọn một dòng cuộn đến vùng tương ứng trong tài liệu; chọn highlight đồng bộ dòng đó. Giữ focus của người dùng khi cập nhật. Thứ tự mặc định theo vị trí trong tài liệu để rà từ đầu đến cuối; có tùy chọn nhóm theo loại. Tìm kiếm/bộ lọc nằm trong inspector và chỉ hiện khi đã có kết quả.

Tách ba hành vi: **Che** (thay nội dung trong đầu ra), **Giữ nguyên** (vẫn là thực thể nhưng không che), **Nhận diện nhầm** (loại khỏi danh sách phát hiện). Vùng giữ nguyên không gạch ngang chữ gốc vì dễ bị hiểu là đã xóa; dùng nét viền đứt hoặc nền trung tính và trạng thái bằng chữ.

Bôi đen có nút “Đánh dấu thông tin” cạnh vùng chọn, truy cập được bằng bàn phím. Trên thiết bị cảm ứng cần thao tác rõ sau khi chọn chữ, không phụ thuộc phím M. Chọn loại qua menu gọn, không mở tám chip chiếm cả chân trang. Thao tác bỏ vùng/bỏ chọn hỗ trợ Hoàn tác trong RAM.

Không gọi số vùng đang che là số vùng “đã rà soát”. Không tự tạo phần trăm hoàn tất nếu chưa có trạng thái rà soát thực sự. Không hiển thị confidence cho quy tắc khi API trả null.

### 7.4. Xem trước và xuất

Giai đoạn Xuất giữ preview là vùng chính; inspector đổi thành panel xuất gồm cách che, ví dụ thay thế và định dạng đầu ra. Có nút Quay lại rà soát. Chuyển giai đoạn không làm mất lựa chọn.

| Nguồn | Lựa chọn trình bày | Giải thích tại điểm chọn |
|---|---|---|
| Văn bản/TXT | Sao chép, TXT | Văn bản đã che |
| DOCX | DOCX, TXT, Sao chép | DOCX giữ định dạng trong phạm vi engine xuất hiện có; nếu xuất không đầy đủ, báo lỗi và gợi ý TXT |
| PDF có lớp chữ | PDF, TXT, Sao chép | PDF đầu ra dạng ảnh, không tìm kiếm được chữ; có giới hạn với chữ vốn nằm trong ảnh |
| Scan đọc bằng OCR | TXT, Sao chép | Chưa xuất PDF scan đã che; không gắn nhãn PDF nếu chưa có khả năng đó |

Một nút chính “Tải bản đã che” đi với định dạng đang chọn; Sao chép là hành động phụ rõ ràng. Không trải đồng thời nhiều nút tải dài trong inspector. Nêu khác biệt TXT/DOCX/PDF trước khi tải, không buộc người dùng đọc tài liệu kỹ thuật.

Cách che cần preview mẫu ngay khi chọn. “Che một phần” nói rõ phần còn lộ; “Giá trị giả” nói rõ nội dung thay thế có thể trông như dữ liệu thật. Số vùng đang giữ nguyên vẫn nhìn thấy trước khi xuất. Không dùng thông báo “Tài liệu an toàn 100%”.

### 7.5. Điện thoại và tablet

- ≥1200px: tài liệu và inspector cạnh nhau; 960–1199px: kiểm tra chiều rộng thực tế, cho phép panel thu gọn.
- <960px: một vùng nội dung chính, chuyển “Tài liệu / Danh sách vùng” bằng điều khiển gọn. Có thể giữ bottom sheet hiện tại nếu prototype chứng minh đọc ngữ cảnh tốt hơn; không khóa lựa chọn này chỉ vì đã có code.
- Thanh đáy khi rà soát chỉ có tóm tắt và “Xem trước và xuất”; không giữ cả dropdown cách che và nhiều nút tải.
- Nếu dùng sheet: chiều cao theo nội dung, nút đóng rõ, focus được quản lý, có Escape và khôi phục focus; không bẫy người dùng trong cuộn lồng nhau.
- Chừa diện tích cho bàn phím ảo và safe-area. Vùng đọc không bị CTA che. Không tính bố cục chỉ bằng các hằng số trừ khỏi `100vh`.
- Ở 320/390/768px, cả trang không cuộn ngang; riêng bảng đánh giá được cuộn có nhãn và tín hiệu còn cột.

### 7.6. Trang Đánh giá

Đầu trang: “Đánh giá hệ thống”, phiên bản dễ đọc và ngày đo. “Báo cáo khớp” là trạng thái dữ liệu, không dùng như huy hiệu bảo đảm chất lượng. Hash engine/model chuyển vào Chi tiết kỹ thuật.

Ba mục: **Hiện tại / Lịch sử / Phương pháp và giới hạn**. Mục Hiện tại có chọn ngôn ngữ/tập dữ liệu, chế độ phát hiện, một dải số liệu, bảng theo loại và lỗi còn lại. Mặc định ưu tiên tập tiếng Việt hiện hành phù hợp giao diện; người dùng đổi được sang Anh hoặc trộn. Không mặc định chọn số F1 cao nhất làm đại diện cả hệ thống.

Desktop dùng bộ chọn ngôn ngữ ngắn và chọn phiên bản tập dữ liệu riêng; mobile dùng select có nhãn. Tập v2 đã xem và bảng v2/v3 chuyển vào Lịch sử, vẫn truy cập được. Không xóa kết quả nghiên cứu chỉ để làm trang ngắn.

Precision/Recall có giải thích ngắn: “Trong số vùng phát hiện, bao nhiêu vùng đúng” / “Trong số vùng cần tìm, tìm được bao nhiêu”. “Chưa che hết” phải giải thích khác biệt với “Bỏ sót”, bao gồm quy tắc đếm và mẫu số đúng từ báo cáo. Số liệu giữ nguyên độ chính xác, CI và provenance; không đổi nhãn để khiến kết quả có vẻ tốt hơn.

Hiển thị nguồn dữ liệu, cỡ mẫu và vai trò tập ngay cạnh bộ chọn. Phân biệt sự kiện “được khóa trước khi đánh giá v4.2” với “đã xem sau đánh giá, không dùng làm test mới cho lần cải tiến tiếp theo”. Không tự sửa `reports/current/evaluation.json` để làm UI đẹp; nếu cần thay metadata, bổ sung hợp đồng API và kiểm tra freshness tương ứng.

## 8. Hợp đồng trạng thái và ngôn ngữ

| Tình huống | Hành vi cần có |
|---|---|
| Đọc tệp / phân tích | Tên công việc, spinner hoặc tiến trình thực nếu backend có; nút Hủy rõ. Không giả lập phần trăm. |
| Thay tài liệu | Chuẩn bị tệp mới ở trạng thái tạm; lỗi/hủy vẫn giữ tài liệu cũ. Chỉ cảnh báo khi thật sự sắp bỏ công sức rà soát. |
| Sửa nội dung | Cho biết kết quả sẽ cần tính lại; hủy request cũ, loại preview cũ, làm sạch selection/pending thuộc tài liệu trước. |
| Đổi độ nhạy | Dùng nhãn “Ưu tiên ít nhầm / Cân bằng / Ưu tiên ít bỏ sót”; giải thích đánh đổi bằng tiếng Việt, giữ quyết định thủ công phù hợp. |
| Tạo lại bản đã che | Tab Đã che vẫn được chọn; vùng xem báo “Đang cập nhật bản đã che…”, không hiển thị bản gốc hoặc cho tải bản cũ. |
| Preview lỗi | Lỗi ngay trong vùng preview, có Thử lại; xuất bị vô hiệu hóa với lý do rõ. |
| Không có kết quả | “Chưa tìm thấy loại thông tin được hỗ trợ. Hãy đọc lại trước khi chia sẻ.” Có cách đánh dấu thủ công và sửa đầu vào. |
| PDF khóa, file hỏng, vượt giới hạn | Thông báo ở khu vực nhập/tệp kèm hướng xử lý; không chỉ tô đỏ một dòng cách xa vấn đề. |
| OCR chưa sẵn sàng | Nêu khả năng thực tế của máy; Trợ giúp OCR có nội dung đọc được trong app. Không chỉ đưa đường dẫn markdown khó mở. |
| Nhiều trang không có chữ / text box / dấu lỗi | Cảnh báo tồn tại qua rà soát và xuất; chỉ rõ phạm vi chưa kiểm tra, không tự biến mất khi request sau thành công. |
| Đánh giá stale/missing/error | Trình bày riêng ba trạng thái, có hành động thử tải lại báo cáo khi phù hợp; không thay bằng kết quả cũ. |
| Xóa phiên | Thuộc menu tài liệu, có ngôn ngữ nêu rõ bỏ tài liệu và quyết định của phiên; không đồng nghĩa với xóa file trên máy. |

Từ ngữ thống nhất: **Tìm thông tin nhạy cảm → Rà soát → Xem trước và xuất → Tải bản đã che**. Tránh “Che đủ nhất” vì dễ gợi ý bảo đảm không bỏ sót. Giữ tên kỹ thuật của entity và enum ở API, chỉ đổi nhãn hiển thị.

## 9. Kế hoạch triển khai theo phụ thuộc

| Đợt | Công việc | File / vùng dự kiến | Điều kiện nghiệm thu |
|---|---|---|---|
| 0 — Chốt bằng chứng | Lưu ảnh baseline trống, review ít/nhiều thực thể, upload, export, evaluation ở desktop/mobile; ghi hành trình chuẩn. | `frontend/tests/e2e/workspace.spec.ts`, bộ ảnh review của thay đổi | Có baseline kiểm tra lại; không ghi đè ảnh cũ rồi gọi là trước/sau. |
| 1 — Lỗi và nội dung | Sửa nhánh preview fallback; thông tin địa chỉ; upload lỗi không mất tài liệu cũ; làm rõ thuật ngữ độ nhạy. | `Workspace.tsx`, `useWorkspace.ts`, `Evaluation.tsx`, `types.ts`, `api.ts` | Kiểm thử lỗi và request chậm chứng minh không hiện bản gốc dưới tab Đã che; thông tin khả năng khớp. |
| 2 — Chốt mẫu thiết kế | So sánh ba font trên cùng nội dung; mockup nhập/review/export/evaluation với token A; review 1440/1024/390px. | Prototype thiết kế, chưa gắn backend | Có mẫu đầy đủ dữ liệu và trạng thái, không chỉ empty state; chọn font và bố cục nhất quán. |
| 3 — Nền giao diện | Token semantic, typography, shell, button/field/menu/tab/notice thống nhất, responsive primitives. | `styles/app.css`, `main.tsx`, `app/App.tsx`, component dùng chung nếu lặp thật | Không còn text cần đọc 10px; màu focus/selected/primary nhất quán; font offline có dấu tiếng Việt. |
| 4 — Nhập và trạng thái | Empty/upload/checking; một CTA; settings disclosure; giới hạn và lỗi theo ngữ cảnh; stage navigation. | `pages/Workspace.tsx`, `app/useWorkspace.ts` | Người dùng biết nhập ở đâu và bấm gì tiếp; chỉ thay tài liệu khi đã đọc thành công. |
| 5 — Rà soát | Bố cục tài liệu, highlight, inspector mới, thứ tự/vị trí, thêm vùng, giữ nguyên/nhận nhầm, hoàn tác; mobile. | `DocumentView.tsx`, `Inspector.tsx`, `Workspace.tsx`, hook | Chọn hai chiều đúng vùng; Unicode không lệch; giá trị dài đọc được; thao tác cảm ứng không phụ thuộc phím tắt. |
| 6 — Xuất | Giai đoạn preview/export, định dạng khả dụng, cảnh báo và tên file. | Component export tách từ `Inspector.tsx`, API hiện tại | TXT/DOCX/PDF đúng khả năng; đổi cách che tạo preview mới; lỗi không cho tải preview cũ. |
| 7 — Đánh giá | Hiện tại/Lịch sử/Phương pháp, dataset selector, bảng responsive, metadata đánh giá. | `Evaluation.tsx`, `types.ts`; backend report chỉ nếu cần metadata mới | Không tràn ngang trang ở 390px; không trộn kết quả hiện tại với lịch sử; vai trò tập diễn đạt đúng. |
| 8 — Hoàn thiện | Keyboard/focus, màn hình nhỏ, copy, lỗi, kiểm thử luồng và review thị giác. | Tests frontend/E2E; docs hướng dẫn | Các tiêu chí bên dưới đạt; ảnh review được xem bằng mắt; build và kiểm thử liên quan qua. |

Không tách mọi phần tử nhỏ thành file. Các ranh giới hữu ích dự kiến là `DocumentIntake`, `ReviewToolbar`, `EntityInspector`, `ExportPanel`, `EvaluationResults`; chỉ tạo khi giúp tách trách nhiệm rõ. Đợt 2 phải thử bộ component dự kiến trên các tương tác khó; đợt 3 có thể cài thư viện cần thiết và xây lớp component dùng chung trên nền đã chọn.

```mermaid
flowchart LR
    A[Baseline và lỗi hiện tại] --> B[Chốt font, màu, wireframe]
    B --> C[Token và app shell]
    C --> D[Nhập tài liệu]
    D --> E[Rà soát desktop và mobile]
    E --> F[Xem trước và xuất]
    C --> G[Trang Đánh giá]
    F --> H[Kiểm thử và review thị giác]
    G --> H
```

## 10. Tiêu chí nghiệm thu

### Thị giác và bố cục

- Mỗi giai đoạn có một hành động chính rõ ràng; thiết lập và thao tác thay/xóa tài liệu không cạnh tranh CTA.
- Cùng một vai trò có cùng font size, độ đậm, màu, padding và trạng thái tương tác.
- Ở 320/390/768/1024/1440px, không có tràn ngang toàn trang, nút chồng chữ, giá trị dài che mất thao tác hoặc footer che nội dung.
- Tài liệu dễ đọc ở zoom 200%; nhãn thực thể không phá dòng; panel vẫn dùng được với tên/email dài.
- Kiểm tra tương phản các cặp màu, focus visible, bàn phím, thứ tự tab và thao tác cảm ứng. Axe là một phần kiểm tra; không xem việc qua axe là bằng chứng giao diện đẹp hoặc dễ dùng.

### Luồng chức năng

- Nhập tiếng Việt/Anh/trộn, Unicode tổ hợp và emoji không làm lệch span.
- Bỏ chọn một lần xuất hiện khác với bỏ cả nhóm; nhận diện nhầm và giữ nguyên có hành vi rõ.
- Đổi độ nhạy giữ quyết định thủ công đúng theo tài liệu; sửa/thay tài liệu không mang pending selection hoặc preview cũ sang tài liệu mới.
- Tệp mới lỗi/hủy không làm mất tài liệu cũ. Hủy khi đọc/phân tích không để kết quả đến muộn ghi đè.
- Giả lập render chậm/lỗi: tab Đã che không hiện bản gốc, không xuất bản cũ.
- Xem trước, sao chép và file xuất dùng cùng lựa chọn và cách che. DOCX/PDF có kiểm tra đầu ra theo khả năng thật của backend.
- Thử TXT, DOCX, PDF có chữ, PDF khóa, file hỏng, quá giới hạn và cảnh báo trích xuất. OCR thực tế chỉ xác nhận khi máy có engine/gói ngôn ngữ tương ứng.
- Báo cáo current/stale/missing đều có giao diện rõ; chọn tập dữ liệu không lấy nhầm số của tập khác.

### Cách kiểm chứng khi triển khai

Chạy frontend build, unit test liên quan và E2E cho các luồng đã đổi. Nếu thay API hoặc cách tính metadata, chạy thêm backend tests và quality gate tương ứng. Bổ sung kiểm thử có ý nghĩa cho fallback preview, giữ tài liệu khi upload lỗi, overflow trang Đánh giá, đồng bộ vùng và định dạng xuất; không viết snapshot test cho từng class CSS.

Thử dùng với 3–5 người chưa biết app: dán một đoạn, tải DOCX, giữ nguyên một số điện thoại, sửa một vùng nhận nhầm, thêm vùng sót, tải đúng định dạng, tìm giới hạn đánh giá. Ghi chỗ họ dừng hoặc hiểu nhầm; chưa khẳng định hiệu quả tăng bao nhiêu trước khi có quan sát.

## 11. Phạm vi vòng đầu và phần để sau

Vòng đầu bao gồm toàn bộ luồng đơn tài liệu, hệ thị giác mới, responsive, sửa nội dung lỗi thời, lỗi preview/upload và trang Đánh giá. Giữ khả năng offline và không lưu nội dung.

Để sau: dark mode, batch nhiều tệp, tài khoản/đám mây, lịch sử, dashboard, chế độ so sánh hai tài liệu và OCR redaction mới. Những việc này cần nhu cầu hoặc thay đổi engine riêng; thêm cùng lúc sẽ làm loãng mục tiêu thiết kế lại.

Không có đề xuất xóa model, tập dữ liệu hay báo cáo nghiên cứu trong kế hoạch này. UI cũ chỉ được gỡ sau khi phần thay thế đã được kiểm chứng; giữ lịch sử kỹ thuật ở nơi phù hợp, giảm việc phơi bày nó trong luồng chính.

## 12. Brief để giao cho người triển khai

Đọc HANDOFF và kế hoạch này, đối chiếu checkout thực tế. Thiết kế lại theo hướng A với mẫu đầy đủ cho nhập, rà soát, xuất và đánh giá; trước tiên chốt font, token và bố cục trên dữ liệu thật của app. Được chủ động cài thư viện UI, font hoặc tương tác cần thiết; chọn theo chất lượng mẫu thiết kế, độ tin cậy hành vi và khả năng bảo trì, không bị ràng buộc phải giữ CSS thuần. Sau đó triển khai từng đợt với thay đổi nhỏ, giữ nguyên engine và hợp đồng xử lý nội dung trừ khi kế hoạch chỉ ra nhu cầu metadata cụ thể. Dùng các tiêu chí nghiệm thu để kiểm tra hành vi và trực tiếp xem giao diện ở cả desktop/mobile. Không coi thay màu, tăng bo góc, thêm card, dùng thư viện nổi tiếng hay chạy axe thành công là hoàn thành việc cải thiện UX.

## 13. Kết quả triển khai và kiểm chứng

### Thiết kế và phạm vi đã hoàn thành

| Hạng mục | Kết quả triển khai | Nguồn kiểm tra |
|---|---|---|
| Hệ thị giác | Nền xám lạnh, surface trắng, xanh dương cho hành động chính; typography, spacing, controls và focus dùng chung. Đã đối chiếu Inter, Source Sans 3 và Be Vietnam Pro trên cùng nội dung tiếng Việt; chọn Inter. | `frontend/src/styles/app.css`, `frontend/src/main.tsx`; xem trực tiếp và bộ ảnh bên dưới. |
| Thư viện | Radix Dialog, Dropdown Menu, Popover, Tabs làm nền hành vi; giao diện tùy chỉnh theo sản phẩm. Inter và IBM Plex Mono phục vụ cục bộ. Gỡ hai font so sánh không được chọn và trang thử tạm. | `frontend/package.json`, lockfile và imports. |
| Nhập tài liệu | Dán văn bản/Tải tài liệu, ví dụ mẫu, khả năng hỗ trợ lấy từ health, kiểm tra bản trích xuất và một CTA chính. Độ nhạy có giải thích, chọn rồi Áp dụng. | `Workspace.tsx`, `Controls.tsx`, E2E nhập và upload. |
| Rà soát | Tab Gốc/Đã che, highlight không chèn chữ vào câu; tìm kiếm, lọc loại, sắp xếp, ngữ cảnh, quyết định theo nhóm/từng lần xuất hiện, đánh dấu thêm và hoàn tác trong RAM. | `Inspector.tsx`, `DocumentView.tsx`, hook; unit và E2E. |
| Xem trước và xuất | Giai đoạn riêng, chọn cách che và định dạng, cảnh báo đúng trường hợp, đếm vùng giữ nguyên; sao chép và tải TXT/DOCX/PDF theo nguồn. | `ExportPanel.tsx`; kiểm tra file thực xuất từ E2E. |
| Trạng thái | Preview đang cập nhật/lỗi không hiện lại bản gốc. Upload lỗi/hủy giữ tài liệu cũ. Tìm lại giữ bố cục, có thể hủy và trở về quyết định cũ. Kết quả đến muộn bị loại. | `useWorkspace.ts`, unit và E2E render chậm/lỗi, upload/cancel. |
| Mobile | Chuyển Tài liệu/Danh sách vùng, chọn giá trị trở về đúng vùng trong tài liệu; thanh xuất gọn. Không còn bottom sheet chứa toàn bộ công cụ xuất. | Xem trực tiếp viewport 390 × 844 và E2E responsive. |
| Đánh giá | Hiện tại/Lịch sử/Phương pháp, mặc định tiếng Việt; chọn ngôn ngữ và mode, bảng cuộn riêng, thông tin nguồn/giới hạn, trạng thái current/stale/missing/error. | `Evaluation.tsx`; E2E và thao tác production. |
| Hướng dẫn | Trợ giúp trong app, phím tắt, OCR và phạm vi hỗ trợ; đồng bộ README và hướng dẫn sử dụng. | `App.tsx`, `docs/README.md`, `docs/user_guide.md`. |

Giữ React/Vite và các API nội dung. Không thêm lưu lịch sử, tài khoản, dịch vụ ngoài hoặc database. Bộ kiểm tra request trên các luồng đã chạy không ghi nhận request đến dịch vụ ngoài. Bản production đã được build vào `frontend/dist` và kiểm tra trực tiếp tại cổng 8000; không cần giữ Vite chạy để sử dụng bản này.

### Bằng chứng kiểm tra

- Production build và kiểm tra TypeScript: `cd frontend` rồi `npm run build`.
- Unit frontend: `npm test`, **17 passed**, gồm vòng đời request, preview, upload thay thế, hoàn tác, Unicode, bàn phím và reduced motion.
- E2E: `npx playwright test`, **17 passed**, không flaky; báo cáo hiện tại ở `reports/frontend-e2e.json`. Bao gồm nhập Việt/Anh/trộn; không có kết quả; xem trước/sao chép/TXT; DOCX/PDF; file khóa/hỏng/quá dung lượng; hủy; sửa văn bản; render chậm/lỗi; nhóm lặp; bộ lọc; lịch sử; stale/missing/error; focus hộp thoại và các màn hình chính với axe.
- Responsive: 320, 390, 768, 1024, 1440 CSS px; thêm viewport 720px tương đương chiều rộng bố cục của desktop 1440px ở zoom 200%. Đây không phải thử trên mọi trình duyệt hay thiết bị vật lý.
- Kiểm tra tải giao diện: 200.000 ký tự và 1.000 vùng mô phỏng vẫn tìm kiếm/lọc được, không tràn trang ở 390px. Test này kiểm tra render UI, không đo tốc độ engine NLP trên dữ liệu đó.
- Kiểm tra file xuất thực từ fixture: DOCX không còn các giá trị tên/CCCD/điện thoại được chọn và metadata tác giả trống; PDF giữ số trang của nguồn và không còn lớp chữ. Backend tests kiểm tra sâu hơn việc xuất.
- Backend trên worktree sau cùng: **119 passed**; `build_eval_sets.py --check` và `check_quality_gate.py` đều qua. Trong lúc triển khai UI có các thay đổi backend/config/báo cáo ngoài phạm vi thay đổi frontend này, đưa runtime lên v4.2.1; đã giữ nguyên và kiểm tra lại với phiên bản đó.
- `npm audit`: không có vulnerability được báo cáo sau khi cập nhật jsdom phục vụ kiểm thử. `git diff --check` qua.
- Các cặp màu chữ chính đã tính tương phản: text/surface 16,22:1; text phụ/canvas 5,90:1; chữ nút chính/nền nút 5,17:1; các cặp notice 6,43–7,94:1. Axe được dùng bổ sung, không coi là chứng nhận toàn bộ khả năng truy cập.

### Ảnh và kết quả có thể xem lại

Ảnh baseline v4.2 được giữ riêng trong `reports/screenshots/baseline-v4.2/`; không ghi đè bằng ảnh mới.

| Màn hình | Desktop | Mobile |
|---|---|---|
| Nhập | [Ảnh nhập liệu](../reports/screenshots/ui-redesign/intake-desktop.png) | [Ảnh nhập liệu mobile](../reports/screenshots/ui-redesign/intake-mobile.png) |
| Tải tài liệu | [Ảnh upload](../reports/screenshots/ui-redesign/upload-desktop.png) | Luồng một cột, kiểm tra trong E2E responsive |
| Rà soát | [Ảnh rà soát](../reports/screenshots/ui-redesign/review-desktop.png) | [Ảnh tài liệu](../reports/screenshots/ui-redesign/review-mobile.png), [danh sách vùng](../reports/screenshots/ui-redesign/entities-mobile.png) |
| Xuất | [Ảnh xem trước/xuất](../reports/screenshots/ui-redesign/export-desktop.png) | [Ảnh xuất mobile](../reports/screenshots/ui-redesign/export-mobile.png) |
| Đánh giá | [Ảnh báo cáo](../reports/screenshots/ui-redesign/evaluation-desktop.png) | [Ảnh báo cáo mobile](../reports/screenshots/ui-redesign/evaluation-mobile.png) |

### Giới hạn của lần nghiệm thu

Đã kiểm tra bằng trình duyệt desktop và viewport mobile, chưa tổ chức thử nghiệm với 3–5 người dùng thật hoặc kiểm tra trên điện thoại vật lý. Các giới hạn nhận diện, OCR và xuất tài liệu của engine vẫn được trình bày trong app; thay giao diện không làm chúng biến mất. Dark mode, batch nhiều tài liệu, lịch sử và tính năng OCR redaction mới tiếp tục nằm ngoài vòng triển khai này như mục 11.

## 14. Định hướng thị giác lần hai — sáng, sắc nét, gọn

> Phần này ghi lại vòng so sánh trước khi chốt. Thiết kế đã duyệt và triển khai hiện tại là **Mono Ink trắng và gọn**, ở mục 15.

### Phản hồi và nguyên nhân

Người dùng đánh giá layout, màu và font của bản đã triển khai vẫn xấu; sau khi được hỏi về phong cách, chọn **“Sáng, sắc nét, gọn như ứng dụng làm việc”**. Vòng này chỉ brainstorm và so sánh phương án, chưa sửa frontend đang chạy.

Các vấn đề thị giác cần giải quyết ở cấu trúc, không chỉ ở vài mã màu:

1. **Quá nhiều tầng trước vùng làm việc.** App bar, tên file/thiết lập, stepper, thông báo rồi toolbar tài liệu khiến công việc bị đẩy xuống dưới. Trên màn hình thấp, cả trang, tài liệu và danh sách đều có thể có thanh cuộn riêng.
2. **Khoảng trống thiếu chủ đích.** Panel tài liệu lớn nhưng phần chữ chỉ chiếm góc trên; trong khi inspector chật vì chứa bộ lọc, nút hàng loạt, danh sách và hướng dẫn. Tỷ lệ hai vùng chưa giúp tập trung đọc.
3. **Nhiều bề mặt cùng một cách xử lý.** Khung bo góc, border xanh nhạt và nền xanh xám xuất hiện gần như ở mọi vùng, làm giao diện giống một tập component hơn là một không gian làm việc thống nhất.
4. **Màu hành động bị dùng rộng.** Xanh dương xuất hiện ở logo, điều hướng, bước, tab, link, checkbox, focus và CTA; highlight nhiều màu trong tài liệu tạo thêm một hệ màu cạnh tranh. Cần quy định rõ vai trò, giảm số điểm nhấn cùng lúc.
5. **Typography chưa tạo nhịp.** Cách dùng Inter hiện tại có nhiều chữ phụ nhỏ và nhạt, chênh lệch heading/body/metadata chưa rõ. Đổi font cần đi cùng cỡ chữ, weight, độ dài dòng và khoảng cách đoạn.

### Ba phương án đã dựng để so sánh

Dùng cùng nội dung mẫu và cùng trạng thái phát hiện năm vùng, để khác biệt đến từ thiết kế. Có thể chọn vùng, giữ nguyên một giá trị và xem bản đã che trong bản phác thảo. Các font mới chỉ được dùng trong phần so sánh; khi triển khai thật phải đóng gói cục bộ.

| Hướng | Bố cục | Màu và typography | Đánh đổi |
|---|---|---|---|
| **Graphite — khuyến nghị** | App bar mỏng; tên file và CTA trong một hàng; tài liệu và inspector nằm trong một vùng liền nhau. Bỏ stepper và status thành các hàng độc lập trong giai đoạn rà soát. | Trắng/xám trung tính, chữ graphite, nút chính màu than; IBM Plex Sans cho UI và tài liệu, weight 400/500/600. Chỉ vùng đang chọn có nền nhấn rõ. | Bớt màu trang trí; chất lượng phụ thuộc nhiều vào căn lề, mật độ và typography. |
| **Reading Canvas** | Trang tài liệu nổi bật; bên cạnh chủ yếu là chi tiết vùng đang chọn và lựa chọn che. Danh sách đầy đủ chuyển thành điều hướng phụ. | Source Sans 3, nội dung đọc thoáng hơn, nền gần trắng, điểm nhấn xanh ngọc trầm. Ít viền và gần như không có card phụ. | Phù hợp đọc kỹ một tài liệu; cần thêm cách nhảy/lọc nhanh khi có nhiều vùng. |
| **Review Queue** | Danh sách vùng bên trái dẫn thao tác; tài liệu ở bên phải. Các hàng phẳng, ranh giới bằng divider; toolbar gắn với vùng tài liệu. | Segoe UI/system cho cảm giác công cụ Windows, chữ đậm vừa phải; tím trầm cho lựa chọn và hành động. | Phù hợp rà liên tiếp nhiều vùng; trên mobile cần chuyển vùng rõ ràng thay vì để cả danh sách phía trên tài liệu. |

Đây là ba cách tổ chức công việc khác nhau, không phải ba skin đổi màu. Reading Canvas chỉ minh họa cách trình bày **văn bản trích xuất**, không hứa hẹn preview nguyên bản DOCX/PDF theo đúng bố cục gốc.

### Hướng đề xuất cho bản tiếp theo

Chọn **Graphite** làm nền: tạo cảm giác ứng dụng làm việc sáng, rõ và gọn đúng sở thích vừa xác nhận. Giữ diện tích đọc có giới hạn như Reading Canvas; inspector vẫn hỗ trợ xem danh sách đầy đủ khi cần.

- **Shell:** cao khoảng 48–52px; logo nhỏ, điều hướng đơn giản. Không dùng badge/logo xanh lớn làm điểm nhấn thường trực.
- **Thanh tài liệu:** tên file và metadata ở trái; thiết lập/CTA ở phải. Tách hành động chính bằng độ tương phản thay vì tô xanh cả hệ thống.
- **Giai đoạn:** ở màn hình nhập có thể giữ chỉ dẫn ba bước; ở màn hình rà soát rút thành nhãn ngữ cảnh gọn, không lặp stepper chiếm một hàng riêng.
- **Thông báo:** lỗi và cảnh báo quan trọng hiện theo ngữ cảnh; kết quả “tìm thấy N vùng” gộp vào header inspector. Không giữ một hàng thành công chỉ để lặp lại số đếm.
- **Tài liệu:** giới hạn độ dài dòng; body thử 17–18px, line-height 1,65–1,75. Nội dung ít thì chiều cao linh hoạt, không kéo thành một ô nhập quá lớn chỉ để lấp viewport.
- **Inspector:** khoảng 280–320px trên desktop; xem giá trị và loại trước, chỉ mở nguồn/placeholder/ngữ cảnh khi chọn. Tìm kiếm và lọc gộp gọn, không lấn phần lớn chiều cao.
- **Màu:** canvas trung tính, surface trắng, chữ đậm hơn; một màu lựa chọn. Dùng kiểu gạch dưới nhẹ cho vùng chưa active, nền nhấn và viền rõ cho active. Tên loại vẫn hiển thị bằng chữ, không bắt người dùng nhớ màu.
- **Typography:** so sánh IBM Plex Sans 14/15px UI, 17/18px tài liệu và Source Sans 3 trên cùng màn hình. Metadata cần đọc nên ở 12–13px; hạn chế weight 600 ở nội dung hàng loạt. Chỉ chốt font sau khi xem tiếng Việt có dấu, email dài, số và văn bản nhiều đoạn.
- **Hình khối:** panel lớn bo nhẹ 4–6px, input/nút 5–6px; không bọc mỗi cụm bằng một card. Shadow chỉ dùng cho lớp nổi.

### Áp dụng cho các màn hình khác

**Nhập:** ô nhập khoảng 760–820px, heading 24–28px, khoảng cách đầu trang gọn. Dán/Tải là hai lựa chọn rõ; giới hạn và trạng thái nằm sát ô nhập. Một CTA chính, không thêm slogan hoặc minh họa trang trí.

**Xuất:** giữ vùng preview rộng, công cụ xuất là một panel nhẹ. Nút tải và định dạng đứng cạnh nhau; cảnh báo che một phần/giá trị giả chỉ hiện ở nơi chọn cách che. Không nhân thêm bảng số đếm hay banner thành công.

**Đánh giá:** typography theo báo cáo, chọn tập dữ liệu/mode trong một toolbar, một dải số liệu và bảng phẳng. Nguồn, CI và giới hạn đọc được nhưng không lấn số liệu chính. Giữ nguyên hợp đồng freshness và nội dung khoa học.

**Mobile:** không chỉ thu nhỏ desktop. Header gọn; một chế độ chính Tài liệu/Danh sách vùng; hành động tiếp theo ở đáy có chỗ dành riêng. Cỡ chữ nội dung ít nhất 16px; giá trị dài ngắt dòng, không cắt mất dữ liệu.

### Cách làm tiếp để tránh lặp lại vòng vừa rồi

1. Chốt một hướng từ bản phác thảo trên **màn hình có nội dung**, rồi dựng thêm đầu vào, xuất và mobile cùng hướng đó.
2. So sánh cùng dữ liệu, cùng kích thước 1440×900, 1366×768 và 390×844. Kiểm tra vị trí CTA, chiều dài dòng, tỷ lệ vùng đọc/inspector và số thanh cuộn cùng lúc.
3. Sau khi định hướng thị giác đủ rõ mới thay token, shell và layout trong app; tận dụng lại trạng thái, API và kiểm thử đã làm.
4. Nghiệm thu hành vi và thị giác riêng: build/tests qua là điều kiện chức năng; phản hồi của người dùng trên mockup và app mới quyết định phần thẩm mỹ đã đạt hay chưa.

## 15. Mono Ink trắng và gọn — đã duyệt và áp dụng

Người dùng đã chốt bản **Mono Ink trắng và gọn**, yêu cầu triển khai đồng bộ toàn bộ UI. Mục này thay thế các đề xuất thị giác chưa được chọn ở mục 14.

### Quy ước dùng chung

| Thành phần | Quy ước hiện tại |
|---|---|
| Nền trang, panel, tài liệu | Trắng `#FFFFFF`; bỏ canvas xanh/xám và khung giấy nổi |
| Chữ và hành động chính | `#111111`; nút chính chữ trắng, hover `#2B2B2B` |
| Chữ phụ | `#454545`; giữ rõ trên nền trắng |
| Viền và lựa chọn | Divider `#D2D2D2`; nền chọn `#ECECEC`; input dùng viền rõ hơn `#8A8A8A` |
| Font | Segoe UI trên Windows, system font trên nền tảng khác; cùng stack cho UI, trường nhập và tài liệu. Code dùng monospace hệ thống |
| Khoảng cách | Token chung 4 / 8 / 12 / 16 / 20 / 24 px; control desktop 36 px, chiều cao nút tối thiểu 44 px trên thiết bị cảm ứng |
| Hình khối | Bo góc 6 px; bề mặt phẳng; shadow dành cho menu, popover và modal |
| Trạng thái | Lựa chọn/tab/focus dùng trắng–đen; cảnh báo và lỗi phân biệt bằng biểu tượng, nhãn “Lưu ý”/“Lỗi” và viền đậm |

### Áp dụng trên từng màn hình

- **Shell:** app bar 44 px, logo viền đơn sắc, điều hướng và trợ giúp dùng cùng typography.
- **Nhập và tải tệp:** heading 26 px, panel 820 px, ô nhập gọn hơn; tab, nút, giới hạn và thiết lập chia sẻ token với các màn hình sau.
- **Rà soát:** danh sách bên trái, tài liệu bên phải trong một bề mặt liền nhau. Header khoảng 64 px; CTA xuất chuyển lên header. Bỏ stepper trong giai đoạn này và thông báo lặp số vùng (vẫn thông báo cho công nghệ hỗ trợ). Tài liệu ngắn tự co theo nội dung; tài liệu dài mới cần cuộn. Highlight thường gạch dưới; vùng active có nền xám rất nhẹ và gạch đậm, vùng giữ nguyên có gạch nét đứt.
- **Xuất:** cùng cấu trúc hai vùng; công cụ xuất bên trái trên desktop, bản xem trước bên phải. Trên mobile xem trước ở trên, công cụ xuống dưới. Giữ chọn định dạng, cách che, các giới hạn và cảnh báo cần thiết.
- **Đánh giá:** Hiện tại, Lịch sử và Phương pháp dùng cùng bảng màu, font và spacing; bỏ card trang trí, giữ divider và bảng phẳng. Các trạng thái stale/missing/error vẫn bảo toàn hợp đồng dữ liệu.
- **Lớp nổi:** trợ giúp, phím tắt, xác nhận, thiết lập và menu tài liệu dùng cùng control, radius, màu và focus.

Đã gỡ hai gói font Inter và IBM Plex Mono không còn được dùng. Không thêm font hoặc dịch vụ tải ngoài. Không thay đổi engine hay hợp đồng API.

### Kiểm tra và bằng chứng

- `npm run build`: TypeScript và production build.
- `npm test`: 17 kiểm thử frontend qua.
- `npx playwright test`: 17 kiểm thử E2E qua, gồm các luồng nhập/xuất TXT/DOCX/PDF, lỗi/hủy, bàn phím, modal, báo cáo và axe.
- Responsive kiểm tra 320, 390, 768, 1024, 1440 px và chiều rộng tương đương zoom 200%. Có kiểm tra danh sách nằm trái tài liệu trên desktop, tài liệu ngắn không bị kéo cao, các vùng không làm tràn ngang.
- Ảnh mới lưu riêng trong `reports/screenshots/mono-ink/`: nhập, upload, rà soát, xuất và đánh giá trên desktop/mobile. Giữ bộ ảnh cũ làm đối chiếu.
- Đã xem trực tiếp các màn hình rà soát, xuất, đánh giá và trợ giúp bằng trình duyệt. Kiểm tra là trên trình duyệt desktop và viewport mô phỏng, chưa thay cho thử trên thiết bị vật lý.
- Hai kiểm thử backend phục vụ frontend (`test_frontend_serving.py`) qua. Đã xác nhận bản production tại `http://127.0.0.1:8000/workspace` tải CSS mới, nền trắng, font Segoe UI/system và nút `#18181B`; không cần giữ Vite chạy để sử dụng.

### Rút gọn trang Đánh giá theo ảnh phản hồi

Đã bỏ năm phần người dùng chụp: **Cách đọc kết quả và nguồn dữ liệu**, **Ví dụ lỗi còn lại**, **Giới hạn cần biết**, **Chi tiết hệ thống**, **Thí nghiệm model tiếng Anh v3**. Gỡ markup, ánh xạ tên thí nghiệm và CSS chỉ phục vụ các phần đó; cập nhật kiểm thử điều hướng Phương pháp và hướng dẫn sử dụng.

### Tăng tương phản và phân cấp trong hệ trắng–đen

- Tăng độ đậm của chữ chính/phụ, viền trường nhập và divider; nền trang/tài liệu vẫn trắng. Header của danh sách và tài liệu có nền xám nhẹ để xác định các vùng công việc.
- Ô nhập văn bản có ranh giới rõ; tab active đậm hơn với gạch dưới 3 px. Nút đang khả dụng và bị vô hiệu hóa có hai cách xử lý dễ phân biệt.
- Mỗi nhóm có nhãn trạng thái “Sẽ che”, số lần được chọn che (ví dụ “1/2 lần sẽ che”) hoặc “Giữ nguyên”. Nhóm active có thanh đen, nền xám và trạng thái trắng trên đen; nhóm giữ nguyên dùng nhãn nét đứt. Nút định vị có `aria-current`.
- Các vùng đã phát hiện có nền xám rất nhẹ và gạch dưới; vùng active đậm hơn. Các lựa chọn che, bảng kết quả và chỉ số F1 chính có phân cấp thống nhất.
- Cảnh báo và lỗi dùng nhãn, biểu tượng và viền đơn sắc thay vì phụ thuộc màu. Không thêm thư viện hoặc đổi logic xử lý tài liệu.
- Bỏ `min-width` cố định của body để chiều rộng khả dụng không bị vượt khi màn hình nhỏ có thanh cuộn dọc. Kiểm tra tràn ngang nay đối chiếu với `documentElement.clientWidth`.

Build và 17 unit test qua; 18 E2E qua, gồm trạng thái tài liệu, điều hướng logo, responsive và axe. Các ảnh trong `reports/screenshots/mono-ink/` được cập nhật theo giao diện này.
