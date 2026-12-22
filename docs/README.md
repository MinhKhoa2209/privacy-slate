# Privacy Slate

Ứng dụng web chạy cục bộ giúp tìm và che thông tin cá nhân trong văn bản **tiếng Việt và tiếng Anh**, kể cả tài liệu tải lên (TXT, DOCX, PDF có chữ hoặc bản scan khi có OCR), trước khi chia sẻ. Giao diện tiếng Việt. Người dùng rà soát từng vùng trước khi xuất kết quả.

- **Tự huấn luyện hoàn toàn:** model nhận dạng thực thể tiếng Anh và word vectors đều train từ đầu, không dùng trọng số pretrained. Tiếng Việt dùng quy tắc tự viết; một model tiếng Việt tự train đã được thử và không được dùng vì kém hơn quy tắc trên tập dev.
- **Chạy offline trên CPU:** không cần GPU, Internet, database hay dịch vụ ngoài. Văn bản và tệp chỉ nằm trong bộ nhớ, không ghi đĩa, không lưu lịch sử.
- **Đánh giá trung thực:** mọi lựa chọn làm trên validation hoặc tập dev; tập kiểm tra được viết và khóa manifest trước khi chỉnh, rồi chỉ chấm một lần sau khi chốt. Trang *Đánh giá* chỉ hiện số liệu khi báo cáo khớp với engine đang chạy.

## Kết quả (engine v4.1, chế độ Cân bằng)

| Tập đánh giá | Văn bản | Thực thể | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|---:|---:|
| Tiếng Anh · holdout v3 | 3.000 | 5.433 | 98,73% | 98,55% | **98,64%** | 98,32–98,92% |
| Tiếng Việt · test v2 (viết tay) | 380 | 398 | 94,85% | 87,94% | **91,26%** | 88,40–93,49% |
| Trộn Việt – Anh · test v2 (viết tay) | 160 | 250 | 92,08% | 74,40% | **82,30%** | 77,27–86,75% |

- **Tiếng Anh:** holdout v3 đã được chấm cho v3 (F1 98,64%); lớp tiếng Anh giữ nguyên model và policy, nên đây là kiểm tra hồi quy. So với v2 trên cùng holdout, v3 tăng **+6,84 điểm F1** (paired bootstrap, CI 95% +6,14 đến +7,55).
- **Tập test v2** (540 văn bản, có thêm nhãn địa chỉ) được viết và khóa trước khi chỉnh v4.1; quy tắc chỉ chỉnh trên ba tập dev. Cùng tập này, engine v4 đạt F1 85,2% (tiếng Việt) và 59,0% (trộn), nên v4.1 tăng **+6,0** và **+23,3 điểm**. Tên người trong văn bản trộn tăng từ 53,3% lên 82,3%.
- **Còn yếu:** tên người trong tin nhắn trộn (recall 73%) và địa chỉ không có số nhà (F1 tiếng Việt 84,6%, trộn 44,4%). Trên tập dev, F1 khoảng 97–98%; khoảng cách với test cho thấy quy tắc khớp tập dev hơn mức tổng quát.
- Các tập tiếng Việt do Claude soạn và gán nhãn thủ công, mọi tên, số và địa chỉ đều giả. Cùng một tác giả viết quy tắc và dữ liệu, nên kết quả có thể lạc quan so với văn bản thật.

Chi tiết: [báo cáo đồ án](project_report.md), [báo cáo đánh giá v3](reports/training_evaluation_v3.md), [model card](reports/model_card.md), [dataset card](reports/dataset_card.md).

## Tính năng

- **Hai ngôn ngữ, tám loại thông tin:** tên người, email, số điện thoại (Việt Nam và quốc tế), địa chỉ Việt Nam, và với nhãn trường đi kèm: CCCD/CMND, mã số thuế, hộ chiếu, số tài khoản. Một dãy số đứng một mình không bị coi là dữ liệu nhạy cảm.
- **Tài liệu tải lên:** chọn tệp hoặc kéo thả TXT, DOCX, PDF (tối đa 10 MB, 50 trang, 200.000 ký tự). Ứng dụng cho xem bản trích xuất, cảnh báo trang không có chữ hoặc dấu tiếng Việt bị tách, rồi mới phân tích. PDF scan được đọc bằng **OCR Tesseract** nếu máy đã cài (không bắt buộc).
- **Xuất đúng định dạng gốc:** ngoài bản `.txt`, tải được **DOCX đã che** (giữ định dạng, thay cả trong bảng, header, footer, text box; xóa metadata; từ chối tệp còn track changes hoặc bình luận) và **PDF đã che dạng ảnh** (mỗi trang vẽ lại thành ảnh, vùng che tô đen, không còn lớp chữ gốc). Máy chủ đọc lại tệp xuất ra và từ chối nếu còn sót giá trị. Xem [ghi chú về cách che PDF](research/pdf_redaction.md).
- **Rà soát:** văn bản và danh sách vùng nằm cạnh nhau và đồng bộ hai chiều. Phím J/K chuyển vùng, Space bật/tắt che, Delete xóa vùng nhận nhầm, M đánh dấu đoạn đang bôi đen. Đổi độ nhạy vẫn giữ các vùng tự đánh dấu và lựa chọn của người dùng. Trên điện thoại, danh sách vùng là một bảng trượt từ dưới lên. Giao diện được kiểm tra tự động bằng axe (WCAG 2.1 AA).
- **Ba mức độ nhạy:** *Ít nhầm nhất*, *Cân bằng* (mặc định), *Che đủ nhất*.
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

**Lớp tiếng Việt** (quy tắc, phát triển trên ba tập dev: 40 + 20 văn bản tiếng Việt, 30 văn bản trộn)
- Tên người: họ phổ biến + 1–4 âm tiết viết hoa, nhãn trường ("Họ và tên:", "Người liên hệ:"), danh xưng ("anh", "chị", "ông"…), câu tự giới thiệu ("mình là…"), tên viết hoa toàn bộ trên biểu mẫu, tên không dấu với họ đặc trưng. Loại trừ tên đường, trường, công ty, địa danh dựa vào từ đứng trước.
- Số điện thoại: đầu số di động/cố định Việt Nam hợp lệ (kể cả +84), hoặc 8–11 chữ số sau từ gợi ý ("SĐT", "hotline", "Zalo"…); bỏ qua khi đứng sau "mã đơn", "hợp đồng", "STK"…
- CCCD/CMND (kiểm tra mã tỉnh), mã số thuế, hộ chiếu, số tài khoản: chỉ khi có nhãn trường đi kèm.
- Địa chỉ: bắt đầu từ từ gợi ý ("Địa chỉ:", "giao tới", "ở"…) hoặc từ chỉ đơn vị (số, tầng, phòng, ngõ, hẻm, chung cư…), nối các phần cách nhau bằng dấu phẩy khi mỗi phần có dạng địa chỉ; cần có từ hành chính (phường, quận, tỉnh…) hoặc tên đường, và loại ngày tháng.
- Văn bản trộn: tên sau lời chào ("Hi", "Thanks", "Gửi", "Cảm ơn", `@tên`), giữ tên nước ngoài do model tiếng Anh tìm được trong đoạn tiếng Việt; họ không dấu trùng từ thường ("La", "Ly") phải có dấu mới được tính.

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
