# Privacy Slate

Ứng dụng web chạy cục bộ giúp tìm và che thông tin cá nhân trong văn bản **tiếng Việt và tiếng Anh**, kể cả tài liệu tải lên (TXT, DOCX, PDF có chữ hoặc bản scan khi có OCR), trước khi chia sẻ. Giao diện tiếng Việt. Người dùng rà soát từng vùng trước khi xuất kết quả.

- **Tự huấn luyện hoàn toàn:** model nhận dạng thực thể tiếng Anh và word vectors đều train từ đầu, không dùng trọng số pretrained. Tiếng Việt dùng quy tắc tự viết; một model tiếng Việt tự train đã được thử và không được dùng vì kém hơn quy tắc trên tập dev.
- **Chạy offline trên CPU:** không cần GPU, Internet, database hay dịch vụ ngoài. Văn bản và tệp chỉ nằm trong bộ nhớ, không ghi đĩa, không lưu lịch sử.
- **Đánh giá trung thực:** mọi lựa chọn làm trên validation hoặc tập dev; tập kiểm tra được viết và khóa manifest trước khi chỉnh, rồi chỉ chấm một lần sau khi chốt. Trang *Đánh giá* chỉ hiện số liệu khi báo cáo khớp với engine đang chạy.

## Kết quả (engine v4.2, chế độ Cân bằng)

| Tập đánh giá | Văn bản | Thực thể | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|---:|---:|
| Tiếng Anh · holdout v3 | 3.000 | 5.433 | 98,75% | 98,53% | **98,64%** | 98,32–98,92% |
| Tiếng Việt · test v3 (viết tay) | 248 | 318 | 93,73% | 89,31% | **91,47%** | 88,46–94,12% |
| Trộn Việt – Anh · test v3 (viết tay) | 191 | 287 | 95,30% | 77,70% | **85,60%** | 81,57–89,26% |

- **Tiếng Anh:** holdout v3 đã được chấm cho v3 (F1 98,64%); lớp tiếng Anh giữ nguyên model và policy, nên đây là kiểm tra hồi quy. So với v2 trên cùng holdout, v3 tăng **+6,84 điểm F1** (paired bootstrap, CI 95% +6,14 đến +7,55).
- **Tập test v3** (439 văn bản, thể loại mới: nhóm Zalo, phiếu giao hàng, hóa đơn, hợp đồng, SMS ngân hàng, Slack, chat hỗ trợ khách hàng) được viết và khóa trước khi chỉnh v4.2; quy tắc chỉ chỉnh trên các tập đã xem. Trên cùng tập này, engine v4.1 đạt 79,3% (tiếng Việt) và 78,3% (trộn), nên v4.2 tăng **+12,2** và **+7,3 điểm**.
- **Còn yếu:** tên người trong tin nhắn trộn (recall 77%) và địa chỉ (F1 70% tiếng Việt, 56% trộn). Trên dữ liệu phát triển F1 khoảng 98%; khoảng cách 7–13 điểm với test cho thấy quy tắc khớp dữ liệu phát triển hơn mức tổng quát.
- Các tập tiếng Việt do Claude soạn và gán nhãn thủ công, mọi tên, số và địa chỉ đều giả. Cùng một tác giả viết quy tắc và dữ liệu, nên kết quả có thể lạc quan so với văn bản thật.

Chi tiết: [báo cáo đồ án](project_report.md), [báo cáo đánh giá v3](reports/training_evaluation_v3.md), [model card](reports/model_card.md), [dataset card](reports/dataset_card.md).

## Tính năng

- **Hai ngôn ngữ, tám loại thông tin:** tên người, email, số điện thoại (Việt Nam và quốc tế), địa chỉ Việt Nam, và với nhãn trường đi kèm: CCCD/CMND, mã số thuế, hộ chiếu, số tài khoản. Một dãy số đứng một mình không bị coi là dữ liệu nhạy cảm.
- **Tài liệu tải lên:** chọn tệp hoặc kéo thả TXT, DOCX, PDF (tối đa 10 MB, 50 trang, 200.000 ký tự). Ứng dụng cho xem bản trích xuất, cảnh báo trang không có chữ hoặc dấu tiếng Việt bị tách, rồi mới phân tích. PDF scan được đọc bằng **OCR Tesseract** nếu máy đã cài (không bắt buộc).
- **Xuất đúng định dạng gốc:** ngoài bản `.txt`, tải được **DOCX đã che** (giữ định dạng, thay cả trong bảng, header, footer, text box; xóa metadata; từ chối tệp còn track changes hoặc bình luận) và **PDF đã che dạng ảnh** (mỗi trang vẽ lại thành ảnh, vùng che tô đen, không còn lớp chữ gốc). Máy chủ đọc lại tệp xuất ra và từ chối nếu còn sót giá trị. Xem [ghi chú về cách che PDF](research/pdf_redaction.md).
- **Rà soát:** luồng Nhập tài liệu → Rà soát → Xuất bản đã che; tài liệu và danh sách vùng đồng bộ hai chiều, có tìm kiếm, lọc loại, xem ngữ cảnh và hoàn tác. Phím J/K chuyển vùng, Space bật/tắt che, Delete loại vùng nhận nhầm, M đánh dấu đoạn đang bôi đen. Đổi độ nhạy giữ quyết định thủ công; thay tệp lỗi hoặc bị hủy giữ phiên đang làm. Trên điện thoại có chuyển Tài liệu / Danh sách vùng và thanh hành động gọn. Kiểm tra tự động bằng axe kết hợp xem trực tiếp desktop/mobile, không coi kết quả axe là chứng nhận khả năng truy cập.
- **Ba mức độ nhạy:** *Ưu tiên ít nhầm*, *Cân bằng* (mặc định), *Ưu tiên ít bỏ sót*; mở thiết lập, đọc đánh đổi và bấm Áp dụng.
- **Ba cách che:** nhãn thay thế (`[PERSON_1]`), che một phần, hoặc giá trị giả nhất quán (tên Việt như "Nguyễn Văn A", số giả dùng đầu số không cấp phát).

## Kỹ thuật NLP áp dụng

**Bài toán:** nhận dạng thực thể ở mức span ký tự. Offset tính theo Unicode code point trên văn bản gốc; mọi thay thế chỉ xảy ra trong vùng được chọn.

**Tiền xử lý chung**
- **Chuẩn hóa Unicode NFC** trên một bản sao, kèm bảng ánh xạ offset về văn bản gốc (văn bản gõ dạng tổ hợp NFD vẫn được nhận và che đúng chỗ).
- **Định tuyến ngôn ngữ theo đoạn** (`vi`, `en`, `mixed`) dựa trên tỉ lệ chữ cái tiếng Việt và từ chức năng, bỏ qua email và đường dẫn; dòng ngắn lấy ngôn ngữ của đoạn gần nhất.
- **Sửa ranh giới span**: cắt nhãn trường dính vào giá trị (`email:a@b.vn`, `SĐT:0912…`) do tokenizer tiếng Anh gộp.

**Lớp tiếng Anh** (giữ nguyên từ v3)
- Dữ liệu NVIDIA Nemotron-PII, nhãn mã hóa theo **BILUO**, chia tập theo UID và loại văn bản gần trùng bằng **MinHash LSH** (shingle 5 từ, 128 hoán vị, ngưỡng Jaccard 0,8).
- **Word vectors FastText tự train** (CBOW, 128 chiều, subword 3–5 ký tự) ghép với **hash embedding** (NORM, PREFIX, SUFFIX, SHAPE).
- Encoder **CNN Maxout** 4 lớp và bộ giải mã **transition-based**; Adam, **warmup + giảm tuyến tính**, dropout 0,2.

**Lớp tiếng Việt** (quy tắc, phát triển trên các tập đã xem: tập dev và test v1–v2, 797 văn bản)
- Tên người: họ phổ biến + 1–4 âm tiết viết hoa, nhãn trường ("Họ và tên:", "Người liên hệ:"), danh xưng ("anh", "chị", "ông"…), câu tự giới thiệu ("mình là…"), tên viết hoa toàn bộ trên biểu mẫu, tên không dấu với họ đặc trưng. Loại trừ tên đường, trường, công ty, địa danh dựa vào từ đứng trước.
- Số điện thoại: đầu số di động/cố định Việt Nam hợp lệ (kể cả +84), hoặc 8–11 chữ số sau từ gợi ý ("SĐT", "hotline", "Zalo"…); bỏ qua khi đứng sau "mã đơn", "hợp đồng", "STK"…
- CCCD/CMND (kiểm tra mã tỉnh), mã số thuế, hộ chiếu, số tài khoản: chỉ khi có nhãn trường đi kèm.
- Địa chỉ: bắt đầu từ từ gợi ý ("Địa chỉ:", "giao tới", "ở"…) hoặc từ chỉ đơn vị (số, tầng, phòng, ngõ, hẻm, chung cư…), nối các phần cách nhau bằng dấu phẩy khi mỗi phần có dạng địa chỉ; cần có từ hành chính (phường, quận, tỉnh…) hoặc tên đường, và loại ngày tháng.
- Văn bản trộn: tên sau lời chào ("Hi", "Thanks", "Gửi", "Cảm ơn", `@tên`), giữ tên nước ngoài do model tiếng Anh tìm được trong đoạn tiếng Việt; họ không dấu trùng từ thường ("La", "Ly") phải có dấu mới được tính.
- Tên không có họ (v4.2): sau danh xưng hoặc vai trò ("Chị Hải Yến", "shipper Hà Văn Tiến", "Driver Sang"), hai–ba âm tiết đều là tên phổ biến và không phải địa danh ("Bảo Long", "Ngoc Bich"), tên đứng cạnh một tên đã biết trong danh sách ("Phuong, Alex, Tùng và Hannah"), lặp lại tên đã thấy, tên viết thường khi gọi ("bạn hoàng ơi"). Các luật này chỉ chạy trong đoạn tiếng Việt và đoạn trộn.
- Số tổng đài 1800/1900; số tài khoản sau "tài khoản", "TK", "account"; bỏ qua số sau "mật khẩu", "wifi".

**Giải quyết chồng lấn:** EMAIL > nhóm định danh có nhãn > PHONE > ADDRESS > PERSON; cùng loại ưu tiên span dài hơn.

**Đánh giá:** Precision/Recall/F1 exact span theo từng loại, số thực thể chưa được che hết, **bootstrap** theo văn bản cho CI, **paired bootstrap** khi so hai hệ thống.

## Kiến trúc

```mermaid
flowchart TB
    U(["Dán văn bản / tải TXT · DOCX · PDF"]) --> EX
    subgraph BE["Backend · FastAPI · chạy cục bộ"]
        EX["/extract<br/>trích xuất trong RAM<br/>trang · đoạn · bảng · OCR"]
        AN["/analyze"]
        N["Chuẩn hóa NFC<br/>+ ánh xạ offset"]
        L["Định tuyến ngôn ngữ<br/>theo đoạn"]
        EN["Lớp tiếng Anh<br/>spaCy NER tự train"]
        VI["Lớp tiếng Việt<br/>quy tắc tên · số · định danh · địa chỉ"]
        R["Sửa ranh giới<br/>giải quyết chồng lấn"]
        RD["/render<br/>nhãn · che một phần · giá trị giả"]
        XP["/export<br/>DOCX giữ định dạng<br/>PDF dạng ảnh"]
    end
    subgraph FE["Frontend · React"]
        CK["Kiểm tra bản trích xuất"]
        RV["Rà soát: văn bản ↔ danh sách vùng"]
        OUT["Bản đã che<br/>sao chép · .txt · .docx · PDF"]
    end
    EX --> CK --> AN
    U -.văn bản dán.-> AN
    AN --> N --> L --> EN & VI --> R --> RV --> RD --> OUT
    RV --> XP --> OUT
```

Chi tiết: [kiến trúc](architecture.md), [API](api.md), [quy trình huấn luyện v3](training_v3.md).

## Bắt đầu nhanh

Yêu cầu: Python 3.12 (x64). Node.js 22.12+ hoặc 24.x chỉ cần cho lần build giao diện đầu tiên.

```powershell
git clone https://github.com/MinhKhoa2209/privacy-slate.git
cd privacy-slate
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-runtime.lock.txt
cd frontend; npm ci; npm run build; cd ..
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

OCR cho PDF scan là tùy chọn: cài [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) kèm gói tiếng Việt, xem [hướng dẫn sử dụng](user_guide.md#pdf-scan-và-ocr).

Ứng dụng mở tại http://127.0.0.1:8000/workspace. Checkpoint đã có sẵn trong `artifacts/ner/`. Nhấn Ctrl+C để dừng server. Cách dùng chi tiết có trong [hướng dẫn sử dụng](user_guide.md).

Đánh giá lại engine hiện tại (cần `data/benchmark/v3/holdout.jsonl`, tạo bằng quy trình v3): `.\.venv\Scripts\python.exe backend\scripts\evaluate_current.py`.
