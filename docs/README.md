# Privacy Slate

Ứng dụng web chạy cục bộ giúp tìm và che thông tin cá nhân trong văn bản **tiếng Việt và tiếng Anh**, kể cả tài liệu tải lên (TXT, DOCX, PDF có chữ), trước khi chia sẻ. Giao diện tiếng Việt. Người dùng rà soát từng vùng trước khi xuất kết quả.

- **Tự huấn luyện hoàn toàn:** model nhận dạng thực thể tiếng Anh và word vectors đều train từ đầu, không dùng trọng số pretrained. Tiếng Việt dùng quy tắc tự viết; một model tiếng Việt tự train đã được thử và không được dùng vì kém hơn quy tắc trên tập dev.
- **Chạy offline trên CPU:** không cần GPU, Internet, database hay dịch vụ ngoài. Văn bản và tệp chỉ nằm trong bộ nhớ, không ghi đĩa, không lưu lịch sử.
- **Đánh giá trung thực:** mọi lựa chọn làm trên validation hoặc tập dev; tập kiểm tra khóa manifest trước và chỉ chấm sau khi chốt. Trang *Đánh giá* chỉ hiện số liệu khi báo cáo khớp với engine đang chạy.

## Kết quả (engine v4, chế độ Cân bằng)

| Tập đánh giá | Văn bản | Thực thể | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|---:|---:|
| Tiếng Anh · holdout v3 | 3.000 | 5.433 | 98,69% | 98,53% | **98,61%** | 98,30–98,89% |
| Tiếng Việt (viết tay) | 127 | 165 | 96,75% | 90,30% | **93,42%** | 90,13–96,32% |
| Trộn Việt – Anh (viết tay) | 40 | 71 | 98,08% | 71,83% | **82,93%** | 74,22–90,23% |

- **Tiếng Anh:** holdout v3 đã được chấm một lần cho v3 (F1 98,64%). Lớp tiếng Anh của v4 giữ nguyên model và policy, nên con số này là kiểm tra hồi quy, không phải ước lượng độc lập. So với v2 trên cùng holdout, v3 tăng **+6,84 điểm F1** (paired bootstrap, CI 95% +6,14 đến +7,55).
- **Tiếng Việt:** CCCD/CMND, mã số thuế và hộ chiếu đạt 100% trên tập nhỏ này; tên người 93,5%; số điện thoại 88,5%.
- **Văn bản trộn:** điểm yếu chính là tên tiếng Anh trong đoạn tiếng Việt và tên không dấu (recall tên người 59%).
- Hai tập tiếng Việt do Claude soạn và gán nhãn thủ công, mọi tên và số đều giả. Tập nhỏ và do cùng một tác giả với quy tắc, nên khoảng tin cậy rộng và kết quả có thể lạc quan.

Chi tiết: [báo cáo đồ án](project_report.md), [báo cáo đánh giá v3](reports/training_evaluation_v3.md), [model card](reports/model_card.md), [dataset card](reports/dataset_card.md).

## Tính năng

- **Hai ngôn ngữ, bảy loại thông tin:** tên người, email, số điện thoại (Việt Nam và quốc tế), và với nhãn trường đi kèm: CCCD/CMND, mã số thuế, hộ chiếu, số tài khoản. Một dãy số đứng một mình không bị coi là dữ liệu nhạy cảm.
- **Tài liệu tải lên:** chọn tệp hoặc kéo thả TXT, DOCX, PDF có chữ (tối đa 10 MB, 50 trang, 200.000 ký tự). Ứng dụng cho xem bản trích xuất, cảnh báo trang không có chữ hoặc dấu tiếng Việt bị tách, rồi mới phân tích. Vị trí của mỗi vùng được ghi theo trang hoặc đoạn. **Ứng dụng che trên văn bản trích xuất; tệp gốc không bị sửa.**
- **Rà soát:** văn bản và danh sách vùng nằm cạnh nhau và đồng bộ hai chiều. Phím J/K chuyển vùng, Space bật/tắt che, Delete xóa vùng nhận nhầm, M đánh dấu đoạn đang bôi đen. Đổi độ nhạy vẫn giữ các vùng tự đánh dấu và lựa chọn của người dùng.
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

**Lớp tiếng Việt** (quy tắc, phát triển trên tập dev 40 văn bản)
- Tên người: họ phổ biến + 1–4 âm tiết viết hoa, nhãn trường ("Họ và tên:", "Người liên hệ:"), danh xưng ("anh", "chị", "ông"…), câu tự giới thiệu ("mình là…"), tên viết hoa toàn bộ trên biểu mẫu, tên không dấu với họ đặc trưng. Loại trừ tên đường, trường, công ty, địa danh dựa vào từ đứng trước.
- Số điện thoại: đầu số di động/cố định Việt Nam hợp lệ (kể cả +84), hoặc 8–11 chữ số sau từ gợi ý ("SĐT", "hotline", "Zalo"…); bỏ qua khi đứng sau "mã đơn", "hợp đồng", "STK"…
- CCCD/CMND (kiểm tra mã tỉnh), mã số thuế, hộ chiếu, số tài khoản: chỉ khi có nhãn trường đi kèm.

**Giải quyết chồng lấn:** EMAIL > nhóm định danh có nhãn > PHONE > PERSON; cùng loại ưu tiên span dài hơn.

**Đánh giá:** Precision/Recall/F1 exact span theo từng loại, số thực thể chưa được che hết, **bootstrap** theo văn bản cho CI, **paired bootstrap** khi so hai hệ thống.

## Kiến trúc

```mermaid
flowchart TB
    U(["Dán văn bản / tải TXT · DOCX · PDF"]) --> EX
    subgraph BE["Backend · FastAPI · chạy cục bộ"]
        EX["/extract<br/>trích xuất trong RAM<br/>trang · đoạn · bảng"]
        AN["/analyze"]
        N["Chuẩn hóa NFC<br/>+ ánh xạ offset"]
        L["Định tuyến ngôn ngữ<br/>theo đoạn"]
        EN["Lớp tiếng Anh<br/>spaCy NER tự train"]
        VI["Lớp tiếng Việt<br/>quy tắc tên · số · định danh"]
        R["Sửa ranh giới<br/>giải quyết chồng lấn"]
        RD["/render<br/>nhãn · che một phần · giá trị giả"]
    end
    subgraph FE["Frontend · React"]
        CK["Kiểm tra bản trích xuất"]
        RV["Rà soát: văn bản ↔ danh sách vùng"]
        OUT["Bản đã che<br/>sao chép · tải .txt"]
    end
    EX --> CK --> AN
    U -.văn bản dán.-> AN
    AN --> N --> L --> EN & VI --> R --> RV --> RD --> OUT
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

Ứng dụng mở tại http://127.0.0.1:8000/workspace. Checkpoint đã có sẵn trong `artifacts/ner/`. Nhấn Ctrl+C để dừng server. Cách dùng chi tiết có trong [hướng dẫn sử dụng](user_guide.md).

Đánh giá lại engine hiện tại (cần `data/benchmark/v3/holdout.jsonl`, tạo bằng quy trình v3): `.\.venv\Scripts\python.exe backend\scripts\evaluate_current.py`.
