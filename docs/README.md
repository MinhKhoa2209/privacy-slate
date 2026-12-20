# Privacy Slate

Ứng dụng web chạy cục bộ giúp phát hiện và che **tên người (PERSON), email (EMAIL) và số điện thoại (PHONE)** trong văn bản tiếng Anh trước khi chia sẻ. Giao diện tiếng Việt. Người dùng rà soát từng vị trí trước khi xuất kết quả.

- **Tự huấn luyện hoàn toàn:** model nhận dạng thực thể và word vectors đều train từ đầu, không dùng trọng số pretrained bên ngoài.
- **Chạy offline trên CPU:** không cần GPU, Internet, database hay dịch vụ bên ngoài. Văn bản chỉ nằm trong bộ nhớ của phiên làm việc.
- **Đánh giá chặt chẽ:** mọi lựa chọn được thực hiện trên validation; tập holdout bị khóa trước khi thí nghiệm và chỉ được chấm một lần.

## Kết quả

Đo trên **holdout v3**: 3.000 document, 5.433 entity gán nhãn, tách biệt theo UID với dữ liệu train/validation.

| Hệ thống | Precision | Recall | F1 | CI 95% của F1 |
|---|---:|---:|---:|---:|
| **v3, chế độ Cân bằng (mặc định)** | 98,75% | 98,53% | **98,64%** | 98,31–98,94% |
| v3, Ưu tiên chính xác | 98,85% | 98,45% | 98,65% | 98,33–98,96% |
| v3, Ưu tiên che đủ | 96,61% | 99,04% | 97,81% | 97,34–98,21% |
| v2 (bản trước) | 95,09% | 88,72% | 91,79% | 91,01–92,57% |
| Chỉ dùng regex | 99,70% | 37,27% | 54,26% | 52,65–55,62% |

- So với v2, F1 tăng **+6,84 điểm** (paired bootstrap, CI 95%: +6,14 đến +7,55); recall tăng +9,81 điểm.
- F1 theo nhãn: PERSON 97,85%, EMAIL 99,59%, PHONE 99,51%.
- Độ trễ p95 của API ≤ 30 ms với văn bản 3.000 ký tự trên CPU.

Số liệu đo trên dữ liệu synthetic, nên chưa đảm bảo hiệu năng tương đương trên văn bản thực. Chi tiết: [báo cáo đánh giá v3](reports/training_evaluation_v3.md), [model card](reports/model_card.md).

## Tính năng

- Phát hiện PERSON, EMAIL, PHONE với ba mức độ nhạy: *Ưu tiên che đủ*, *Cân bằng*, *Ưu tiên chính xác*.
- Rà soát từng vị trí: chọn hoặc bỏ chọn theo nhóm hay từng lần xuất hiện, xóa vùng nhận nhầm, tự đánh dấu vùng bị bỏ sót.
- Ba kiểu che: placeholder (`[PERSON_1]`), che một phần (`j***@gmail.com`), hoặc giá trị giả nhất quán.
- Nhập file TXT, sao chép bản đã che, tải về dạng TXT.
- Trang *Đánh giá* hiển thị kết quả thí nghiệm, learning curve và kết quả holdout kèm khoảng tin cậy.

## Kỹ thuật NLP áp dụng

**Bài toán:** Named Entity Recognition ở mức span ký tự, đầu ra là offset theo Unicode code point trên văn bản gốc (không lowercase, không strip), để thay thế chính xác mà không làm đổi phần còn lại.

**Chuẩn bị dữ liệu**
- Chuẩn hóa nhãn nguồn của Nemotron-PII về 3 nhãn; số fax tính là PHONE, danh xưng ("Dr.", "Nurse") không thuộc PERSON.
- Tách từ bằng tokenizer luật của spaCy, căn span ký tự sang token theo chế độ strict và mã hóa nhãn theo sơ đồ **BILUO**.
- Chia tập theo UID và nhóm văn bản chuẩn hóa; phát hiện văn bản gần trùng bằng **MinHash LSH** trên shingle 5 từ (128 hoán vị, ngưỡng Jaccard 0,8) để tránh rò rỉ giữa các tập.

**Biểu diễn từ**
- **Word vectors FastText tự train** (CBOW, 128 chiều, subword n-gram 3–5 ký tự) trên văn bản của tập train, giúp xử lý từ hiếm và tên chưa gặp.
- **Hash embedding** (MultiHashEmbed) từ các đặc trưng NORM, PREFIX, SUFFIX, SHAPE, ghép với static vectors.

**Mô hình nhận dạng thực thể**
- Encoder ngữ cảnh **CNN Maxout** 4 lớp (cửa sổ ±1 token mỗi lớp).
- Bộ giải mã **transition-based** (shift-reduce) dự đoán chuỗi hành động BILUO, giải mã greedy.
- Huấn luyện với Adam, lịch learning rate **warmup + giảm tuyến tính**, dropout 0,2, batch size tăng dần, early stopping theo F1 trên validation.

**Hậu xử lý theo luật (theo mức độ nhạy)**
- Regex cho EMAIL và PHONE kèm kiểm tra ngữ cảnh (loại ngày tháng, yêu cầu 8–15 chữ số).
- Bắt tên theo nhãn trường (`Name:`, `Patient name:`…), lan truyền tên đã phát hiện sang các lần xuất hiện khác, bỏ danh xưng, denylist từ viết hoa không phải tên (rút từ tập train).
- Giải quyết chồng lấn theo độ ưu tiên EMAIL > PHONE > PERSON.

**Ẩn danh hóa:** placeholder nhất quán theo giá trị đã chuẩn hóa (cùng tên → cùng `[PERSON_n]`), che một phần, hoặc thay bằng giá trị giả nhất quán.

**Đánh giá:** Precision/Recall/F1 micro theo exact span, kèm overlap F1 và F2; khoảng tin cậy bằng **bootstrap**, so sánh hai hệ thống bằng **paired bootstrap**; phân tích theo lát cắt (độ dài, locale, định dạng tài liệu).

## Kiến trúc

**Huấn luyện** (offline, GPU, chạy một lần):

```mermaid
flowchart LR
    A[("Nemotron-PII<br/>Parquet đã pin")] --> B["Chuẩn hóa nhãn v3<br/>span → token BILUO"]
    B --> C["Chia theo UID<br/>MinHash LSH chống trùng"]
    C --> H[("Holdout v3<br/>khóa trước thí nghiệm")]
    C --> D["FastText tự train<br/>word vectors 128d"]
    C --> E["spaCy NER<br/>CNN + transition-based"]
    D --> E
    E --> F["Chọn cấu hình trên validation<br/>2 seed, quy tắc khai báo trước"]
    F --> G[("Checkpoint<br/>ner-745f3e7a2fae")]
    G --> X["Chấm holdout<br/>một lần duy nhất"]
    H --> X
```

**Ứng dụng** (offline, CPU):

```mermaid
flowchart TB
    U(["Người dùng dán văn bản / nhập TXT"]) --> UI
    subgraph FE["Frontend · React + Vite"]
        UI["Workspace<br/>chọn mức độ nhạy"]
        RV["Rà soát<br/>chọn · bỏ chọn · tự đánh dấu"]
        OUT["Bản đã che<br/>sao chép · tải TXT"]
    end
    subgraph BE["Backend · FastAPI"]
        AN["/analyze"]
        NER["spaCy NER<br/>model tự train"]
        RULE["Luật theo độ nhạy<br/>regex · gợi ý trường · lan truyền tên · denylist"]
        RES["Giải quyết chồng lấn<br/>EMAIL > PHONE > PERSON"]
        RD["/render · Pseudonymizer<br/>placeholder · che một phần · giá trị giả"]
    end
    UI --> AN --> NER --> RULE --> RES --> RV
    RV --> RD --> OUT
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

Ứng dụng mở tại http://127.0.0.1:8000/workspace. Checkpoint đã có sẵn trong `artifacts/ner/`. Nhấn Ctrl+C để dừng server.

Khi phát triển giao diện, chạy `run_app.py --open`: Vite phục vụ frontend ở cổng 5173, API ở cổng 8000. Cách dùng chi tiết có trong [hướng dẫn sử dụng](user_guide.md).
