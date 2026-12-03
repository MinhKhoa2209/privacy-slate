# PRIVACY SLATE — KẾ HOẠCH XÂY DỰNG WEB APP NLP

> Bản thiết kế/lịch sử v1. Trạng thái, policy và kết quả hiện tại xem [review 03/12/2026](review_2026-12-03.md) và [README](README.md). Các số test v1 bên dưới không phải holdout mới của v2.

> **Đề tài đã chọn:** rà soát và thay thế thông tin cá nhân trước khi chia sẻ văn bản với công cụ AI.  
> **Ngày cập nhật:** 02/12/2026.  
> **Trạng thái:** MVP local và bộ bàn giao đã hoàn thiện. Kiểm thử đạt: 39 backend, 7 frontend unit, 9 browser E2E, 1 production/offline; build đạt. Parity CPU/GPU khớp 1.004/1.004; NER test F1 94,18%, hybrid 87,13%. [Kiểm chứng cuối](../reports/final_verification.json), [bàn giao](handoff.md), [báo cáo đồ án](project_report.md). P1 là backlog tùy chọn.  
> **MVP:** tên người, email, số điện thoại; văn bản tiếng Anh; ưu tiên training GPU, inference web chạy local trên CPU.  
> **Bắt buộc:** huấn luyện model NER từ đầu và phục vụ checkpoint của nhóm.  
> **Thư mục dự án:** `D:/Documents/NLP/privacy-slate/`.  
> **Kế hoạch Inbox Lens cũ:** lưu riêng tại plan_inbox_lens.md (tài liệu học phần trong workspace gốc, không đóng gói repo).

**Cách đọc:** mục 1–5 chốt vấn đề và phạm vi; 6–10 mô tả NLP và dữ liệu; 11–15 thiết kế UI/UX; 16–20 kiến trúc, API và đánh giá; 21–26 triển khai, demo và nguồn tham khảo.

## 1. Ý tưởng và giá trị sử dụng

Privacy Slate là bước rà soát trước khi người dùng đưa email, ghi chú hoặc hội thoại vào một công cụ AI. Người dùng dán văn bản, xem các thông tin được phát hiện, chọn phần cần thay thế rồi sao chép bản đã xử lý.

Ví dụ minh họa mục tiêu, không phải output đã chạy:

- Trước: “Please contact John Smith at john@example.com. John Smith will reply tomorrow.”
- Sau: “Please contact [PERSON_1] at [EMAIL_1]. [PERSON_1] will reply tomorrow.”

App giữ phần nội dung xung quanh và dùng ký hiệu nhất quán để văn bản vẫn đọc được. Tính nhất quán chỉ áp dụng cho chuỗi thông tin được đối chiếu theo quy tắc trong cùng tài liệu, chưa phải hiểu danh tính con người.

**Thông điệp sản phẩm:** “Rà soát thông tin cá nhân trước khi chia sẻ.”

Không dùng thông điệp “ẩn danh hoàn toàn”, “an toàn 100%” hoặc “đã tuân thủ pháp luật”. Việc thay tên/email/phone chưa loại được mọi cách nhận diện một người qua ngữ cảnh.

## 2. Pain point trong bối cảnh năm 2026

Việc đưa nội dung công việc vào công cụ AI tạo ra nhu cầu rà soát thông tin trước khi chia sẻ. OWASP 2026 liệt kê sensitive information disclosure là rủi ro của hệ thống tích hợp LLM, có thể liên quan cả nội dung đầu ra và các kênh xử lý khác. [Nguồn OWASP 2026](https://genai.owasp.org/llm2026/llm022026-sensitive-information-disclosure/).

Privacy Slate chọn một phần nhỏ của vấn đề: **hỗ trợ người dùng nhận diện và thay thế ba nhóm thông tin trong văn bản đầu vào**. Công cụ không kiểm soát dữ liệu mà một nền tảng AI đã lưu, không đánh giá chính sách của nền tảng và không thay thế quy trình bảo vệ dữ liệu của tổ chức.

### 2.1. Tình huống sử dụng

| Người dùng | Tình huống | Giá trị app |
|---|---|---|
| Sinh viên | Muốn nhờ AI chỉnh một email có tên và thông tin liên hệ | Có bản văn bản dùng ký hiệu thay thế |
| Nhân viên hỗ trợ | Muốn chia sẻ nội dung ticket để tham khảo cách trả lời | Rà soát thông tin khách hàng trước |
| Người chuẩn bị dữ liệu demo | Có đoạn văn chứa thông tin liên hệ | Tạo bản minh họa ít lộ các trường trực tiếp |
| Sinh viên NLP | Cần hiểu model tìm thông tin ở vị trí nào | Xem span, loại thực thể và cách detector hoạt động |

Không cần kết nối chatbot thật để chứng minh các luồng này.

### 2.2. Điểm khác biệt của đồ án

- Đầu ra là văn bản sử dụng được, không chỉ một nhãn phân loại.
- Người dùng nhìn thấy và điều chỉnh kết quả theo từng lần xuất hiện.
- Có giải thích đơn giản: email/phone theo mẫu, tên người theo model NER.
- Giữ được quy trình kiểm tra của con người; không tự gửi sang dịch vụ AI.
- Có benchmark theo vị trí thực thể để đo phần phát hiện, tách khỏi đánh giá việc thay thế.

Không tuyên bố đây là ý tưởng chưa từng tồn tại. Điểm phù hợp với đồ án nằm ở phạm vi gọn, tính minh bạch và luồng demo có thể kiểm chứng.

## 3. Phạm vi đã chốt

### 3.1. P0 — đã hoàn thành

1. Nhập/dán văn bản tiếng Anh, tối đa 10.000 ký tự theo Unicode code point.
2. Phát hiện ba loại: PERSON, EMAIL, PHONE.
3. Hiển thị nguyên văn có highlight và danh sách lần xuất hiện.
4. Cho chọn/bỏ chọn những span đã phát hiện.
5. Thay span được chọn bằng placeholder nhất quán trong cùng tài liệu.
6. Xem trước và sao chép hoặc tải TXT chứa bản đã thay thế.
7. Hiển thị detector/rule đã tạo ra kết quả; không bịa điểm confidence.
8. Trang giải thích pipeline, nguồn dataset và số liệu đánh giá thật.
9. Bộ ví dụ tự viết, có ca đúng và ca dễ nhầm.
10. Nút xóa toàn bộ nội dung phiên làm việc.
11. Huấn luyện NER từ đầu cho PERSON, EMAIL, PHONE; lưu config, learning curve và checkpoint.
12. Chọn checkpoint trên validation; app load chính checkpoint đã được đánh giá.

### 3.2. P1 — chỉ làm sau khi P0 ổn

- Đọc file TXT UTF-8 nhỏ; không cần quản lý upload trên server.
- Cho người dùng đánh dấu thủ công một span bị bỏ sót.
- So sánh regex-only, spaCy-only và hybrid trên cùng bộ benchmark.
- Mask một phần số điện thoại thay vì thay toàn bộ; cần kiểm tra quy tắc riêng.
- Import nhiều tài liệu nhỏ, mỗi tài liệu có mapping riêng.
- Thử PERSON detector tốt hơn nếu bản nhỏ không đủ chất lượng.
- Mở rộng dữ liệu/recognizer tiếng Việt sau khi có benchmark phù hợp.

### 3.3. Ngoài phạm vi

OCR, PDF, Word, ảnh, audio; tự gửi vào ChatGPT; browser extension; email integration; đăng nhập; database người dùng; khôi phục danh tính; coreference; phát hiện API key hoặc toàn bộ PII/PHI; kiểm tra pháp lý; training LLM; dashboard nhiều người dùng.

Giữ **hai màn hình chính**: Workspace và Mô hình & đánh giá.

## 4. Kiến thức NLP sử dụng và liên hệ bài tập

| Kiến thức | Tham chiếu trong workspace | Áp dụng |
|---|---|---|
| NLP pipeline | Slide NLP Pipeline | Input → detector → hợp nhất span → người dùng rà soát → thay thế |
| Regex và tokenization | Bài 01 preprocessing, slide regex | Email/phone, token và vị trí trong văn bản |
| Ngữ cảnh và biểu diễn | Các bài 02, CBOW, RNN | Giải thích vì sao tên người cần ngữ cảnh; không cần chạy tất cả model |
| Information extraction | Đề cương học phần | Trích xuất PERSON/EMAIL/PHONE và offsets |
| Supervised learning | Các bài phân loại, RNN/GRU | Huấn luyện NER trên dữ liệu có nhãn span, chọn checkpoint và đánh giá tập chưa dùng để học |
| Precision/recall/F1 | Bài 07, slide Evaluation | Đo phát hiện đúng và bỏ sót theo entity span |
| Kiểm tra ví dụ và giới hạn | Bài 08 và bản optimized | Xem FP/FN, không chỉ trình bày một metric cao |

**Không dùng TF-IDF + Logistic Regression làm mô hình chính** vì tác vụ cần trả về vị trí từng thực thể, không chỉ gán một nhãn cho cả tài liệu. Không thêm sentiment, topic modeling hoặc chatbot để tăng số kỹ thuật.

Bài học quan trọng khi chuyển đề tài: ở SMS classification có thể lowercase và thay số trước khi vector hóa; ở đây phải giữ nguyên chữ hoa, số và vị trí vì đó là thông tin cần tìm.

## 5. Phương pháp triển khai đề xuất

Chọn pipeline **NER do nhóm huấn luyện + regex + bộ xử lý span tự viết**.

- Regex cho EMAIL và PHONE.
- Model NER spaCy khởi tạo từ pipeline tiếng Anh trống, học PERSON/EMAIL/PHONE trên dataset dự án.
- Hợp nhất kết quả, giải quyết overlap, tạo ID và giải thích nguồn.
- Người dùng chọn các span.
- Renderer thay thế span bằng placeholder.

### 5.1. Vì sao chọn cách này?

- Có thể giải thích từng thành phần.
- Training ưu tiên GPU NVIDIA khi môi trường đã xác minh; inference CPU, không cần API LLM.
- Regex phù hợp trường có cấu trúc; NER giúp xử lý tên dựa trên ngữ cảnh.
- Nhóm tự xây phần orchestration, span resolution, pseudonymization, đánh giá và UI, thay vì chỉ bọc một dịch vụ bên ngoài.

### 5.2. Vai trò Presidio

[Presidio](https://presidio.dataprivacystack.org/) là hệ thống tham khảo vì có mô hình kết hợp recognizer/rule/NLP. MVP không cần dùng nó làm dependency để tránh phải giải thích cả framework.

Có thể so sánh Presidio sau nếu còn thời gian, nhưng không triển khai đồng thời hai engine phục vụ ngay từ đầu. Nếu đổi sang Presidio phải sửa model card và explanation cho đúng engine thực tế.

### 5.3. Training là yêu cầu bắt buộc

Khởi tạo `spacy.blank("en")`, thêm thành phần NER và ba nhãn PERSON, EMAIL, PHONE. Không nạp checkpoint `en_core_web_sm`, embedding pretrained hoặc transformer vào model chính. Tokenizer tiếng Anh có sẵn là thành phần xử lý văn bản, không phải trọng số NER pretrained.

Kiến trúc khởi đầu là NER transition-based của spaCy với bộ mã hóa tok2vec học từ đầu theo config được lưu. Không mô tả model như RNN/BiLSTM nếu config thực tế không dùng kiến trúc đó. Model học vị trí và loại thực thể từ token/ngữ cảnh, khác với LR phân loại cả tài liệu.

App load `artifacts/ner/model-best/` do nhóm huấn luyện. Model pretrained chỉ là baseline đối chiếu tùy chọn, không được thay vào runtime mà vẫn ghi là model tự train.

### 5.4. Protocol training

1. Sau audit, dự kiến lấy 6.000 tài liệu training và 1.000 validation từ official train; 1.000 test từ official test. Số lượng cuối chốt theo độ phủ nhãn và tài nguyên.
2. Lưu split manifest; normalized group không giao nhau giữa các tập. Không lấy test để phát triển rule.
3. Tạo spaCy DocBin từ raw text và gold spans đã mapping. Kiểm tra token-span alignment strict; nếu lệch phải xem lại tokenizer/annotation, không âm thầm đổi ground truth.
4. Dùng cùng tokenizer và label mapping ở prepare, train và inference.
5. Chạy smoke training trên khoảng 100 tài liệu để kiểm tra loss/checkpoint trước; đây không phải benchmark chính.
6. Khởi đầu seed 42, tối đa 30 epochs, dropout 0,2; Adam và learning rate khởi đầu 0,001 nếu config/phiên bản đã khóa hỗ trợ. Lưu config optimizer thực tế và xử lý cảnh báo.
7. Mini-batch giới hạn theo số token để tránh tài liệu dài gây tràn RAM/VRAM. Trên GPU 4 GB, khởi đầu khoảng 1.000 token/batch, đo rồi tăng hoặc giảm; đây không phải kích thước chắc chắn phù hợp mọi tài liệu. Không cắt tài liệu hoặc entity âm thầm; nếu chia đoạn, chỉ chia ở ranh giới không cắt gold span và ghi metadata.
8. Mỗi epoch đo validation entity micro-F1 và F1 từng loại; giữ model-best theo micro-F1. Early stopping sau 5 epochs không cải thiện tối thiểu 0,001; khi hòa giữ checkpoint sớm hơn.
9. Lưu training history, train loss, validation F1, seed và thời gian train; đồ thị dùng log thật.
10. Khóa checkpoint và rules rồi đánh giá NER-only và hybrid trên cùng test một lần. Không dùng test để chọn epoch/threshold/rule.
11. App phục vụ checkpoint này, không train lại khi nhận request. Training chính ưu tiên GPU 0 sau preflight; đo throughput/VRAM trước khi tăng dữ liệu. Inference web và kiểm tra parity dùng CPU để demo không phụ thuộc GPU.

Nếu model chưa đạt chất lượng, dùng train/validation để cải tiến và báo lỗi thật. Không âm thầm thay bằng pretrained để che kết quả. Fine-tune pretrained chỉ là thực nghiệm riêng nếu còn thời gian, không thay thế yêu cầu training từ đầu.

### 5.5. Training GPU theo cấu hình máy đã kiểm tra

Snapshot local ngày 02/12/2026:

| Thành phần | Quan sát |
|---|---|
| GPU | NVIDIA GeForce RTX 3050 Laptop GPU |
| VRAM | 4.096 MiB, khoảng 4 GB |
| Driver | 595.79 |
| CUDA version nvidia-smi hiển thị | 13.2; đây là khả năng hỗ trợ của driver, không chứng minh CUDA Toolkit/runtime đã cài |
| Python mặc định | C:/Python313/python.exe, 3.13.7 |
| PyTorch hiện có | 2.10.0 bản CPU: torch.version.cuda = None, CUDA unavailable |
| spaCy/Thinc/CuPy | Chưa cài trong Python mặc định được kiểm tra |

GPU có thể giúp training model NER nhỏ, nhưng không cam kết tốc độ trước khi benchmark. Corpus/batch nhỏ có thể không tận dụng GPU hiệu quả.

**Thiết lập môi trường khi triển khai:**

1. Tạo môi trường riêng `privacy-slate/.venv`, không thay packages của notebook cũ.
2. spaCy NER/tok2vec dùng Thinc/CuPy để tăng tốc. Không dùng riêng kết quả torch.cuda.is_available() để kết luận engine spaCy có dùng được GPU không.
3. Chọn đúng một gói CuPy và CUDA runtime tương thích Python/Windows/driver/spaCy/Thinc. CUDA 12.x là một phương án cần kiểm tra dependencies; không bắt buộc cài 13.2 chỉ vì nvidia-smi hiển thị số đó.
4. Chọn wheel hoặc conda environment theo tài liệu chính thức; không cài đồng thời cupy, cupy-cuda12x và cupy-cuda13x. Nếu cần runtime bổ sung, dùng cách được tài liệu của phiên bản đã chọn hỗ trợ.
5. Preflight: CuPy thấy GPU, phép tính GPU nhỏ chạy thành công, `spacy.require_gpu(0)` thành công trước khi tạo/load model training.
6. Với CLI spaCy, train bằng `--gpu-id 0`. Script riêng có `--device gpu` và gọi require_gpu trước khi khởi tạo model.
7. Khi yêu cầu GPU nhưng preflight thất bại, dừng với lỗi rõ; không âm thầm chuyển CPU. CPU chỉ dùng khi được chọn tường minh và log đúng device.

**VRAM 4 GB và quản lý thời gian:**

- Giữ NER/tok2vec nhỏ học từ đầu; không tự đổi sang Transformer lớn vì có GPU.
- Smoke training khoảng 100 tài liệu; đo loss, throughput và peak VRAM trước training chính.
- Khởi đầu token-budget nhỏ; giảm khi OOM và ghi lại config. Không âm thầm bỏ tài liệu dài gây OOM.
- Không mặc định bật mixed precision/gradient accumulation theo công thức PyTorch; chỉ dùng nếu stack/loop hiện tại hỗ trợ và được kiểm tra.
- Ghi GPU, driver, runtime, CuPy/Thinc/spaCy versions, device, thời gian/epoch và throughput vào manifest.
- Nếu báo mức tăng tốc, benchmark CPU/GPU trên cùng subset/config và tính cả validation; không bịa số lần nhanh hơn.
- Có thể tăng train từ 6.000 lên 12.000–20.000 tài liệu sau khi đo tài nguyên và validation. Giữ validation/test cố định, các subset train lồng nhau; không chọn kích thước bằng test F1.
- Sau training, load model-best trên CPU và kiểm tra output/metrics trong dung sai. Web dùng inference CPU để không phải giữ GPU cho demo. Môi trường phục vụ có thể tách dependency GPU sau khi xác minh load checkpoint CPU đúng.

Nguồn: [spaCy GPU installation](https://spacy.io/usage), [CuPy installation](https://docs.cupy.dev/en/stable/install.html), [spacy.require_gpu](https://spacy.io/api/top-level#spacy.require_gpu), [train CLI](https://spacy.io/api/cli#train).

### 5.6. Môi trường GPU đã được thiết lập thực tế — 02/12/2026

Đã tạo `privacy-slate/.venv` với Python 3.12.10, spaCy 3.8.18, Thinc 8.3.14, cupy-cuda12x 14.2.0 và CUDA runtime 12.9 từ PyPI. Python mặc định và PyTorch CPU của các notebook cũ không bị thay thế. Snapshot ở mục 5.5 mô tả Python hệ thống trước bước này, không phải môi trường dự án hiện tại.

Đã kiểm tra dependency compatibility, phép tính CuPy trên GPU, `spacy.require_gpu(0)` và ba lượt update NER synthetic: backend là cupy, parameters trên GPU và trọng số thực sự thay đổi. Đây là bước xác minh môi trường. Sau đó đã train model chính trên dataset và benchmark; kết quả nằm trong `reports/training_evaluation.md`.

Phiên bản đầy đủ: `requirements-gpu.lock.txt`. Hướng dẫn chạy và tái tạo: `README.md`. Báo cáo thực tế: `artifacts/gpu_environment.json`. Script: `backend/scripts/check_gpu.py`, tùy chọn `--smoke-train` để xác minh một lượt training nhỏ.

## 6. Input, target và output

### 6.1. Input

Một chuỗi văn bản nguyên trạng. Không gửi kèm danh sách tên/email cần tìm, nhãn thật hoặc target_text khi chạy inference.

### 6.2. Target khi đánh giá

Tập annotation dạng `(start, end, canonical_label)`:

- `start`: vị trí ký tự đầu.
- `end`: vị trí ngay sau ký tự cuối.
- Quy ước nửa mở: `text[start:end]`.
- Nhãn thuộc PERSON, EMAIL, PHONE sau bước mapping có kiểm tra.

Đây là bài toán entity extraction/span detection, không phải classification một nhãn cho toàn văn bản.

### 6.3. Output phân tích

- Các span được nhận diện, vị trí và loại.
- Nguồn: regex/rule hoặc NER do nhóm huấn luyện, kèm checkpoint version.
- Trạng thái resolved hoặc cần rà soát nếu có dấu hiệu mơ hồ.
- Model/rule version.
- Tổng số lần xuất hiện và số giá trị khác nhau trong phạm vi tài liệu.

### 6.4. Output thay thế

- Văn bản mới chỉ thay span được chọn.
- Các placeholder như [PERSON_1], [EMAIL_1], [PHONE_1].
- Tổng số lần thay và số lần người dùng chủ động giữ lại.
- Không mặc định export bảng ánh xạ ra danh tính gốc.

“Không phát hiện” khác “không có thông tin nhạy cảm”. UI phải dùng câu đầu tiên.

## 7. Dataset chính và điều kiện sử dụng

### 7.1. Chọn NVIDIA Nemotron-PII

| Mục | Quyết định |
|---|---|
| Nguồn | [NVIDIA Nemotron-PII trên Hugging Face](https://huggingface.co/datasets/nvidia/Nemotron-PII) |
| Dataset card | [README gốc](https://huggingface.co/datasets/nvidia/Nemotron-PII/raw/main/README.md) |
| Đặc điểm nguồn công bố | Dữ liệu tổng hợp tiếng Anh, có annotation vị trí thực thể |
| Quy mô theo card | 100.000 bản ghi; train/test 50.000/50.000 |
| Giấy phép theo card | CC BY 4.0 |
| Trường quan trọng | uid, text, spans và metadata miền/định dạng |
| Phạm vi đồ án | Ba nhóm P0; train subset trên GPU, benchmark và inference CPU để demo |
| Citation | Ghi NVIDIA, tác giả/citation theo card, revision, link và thay đổi đã thực hiện |

Đây là thông tin từ dataset card, **chưa phải số dòng đã audit/download đầy đủ trong dự án**. Khi triển khai cần chốt revision, đọc license/readme đi kèm và xác minh schema trên file thật.

Dữ liệu tổng hợp giúp tạo benchmark có nhãn, nhưng không chứng minh detector đạt cùng chất lượng trên email thật.

### 7.2. Vì sao đổi nguồn so với đề xuất AI4Privacy 200k ban đầu?

[AI4Privacy 200k](https://huggingface.co/datasets/ai4privacy/pii-masking-200k) vẫn có giá trị tham khảo. Tuy nhiên, README hiện tại được kiểm tra chưa nêu rõ license, nên không suy ra quyền sử dụng chỉ từ việc có thể tải dataset.

Chọn Nemotron-PII làm nguồn chính vì card nêu rõ license và có annotation phù hợp. Nếu sau này làm rõ được điều kiện của AI4Privacy, có thể dùng làm đánh giá ngoài miền; không trộn hai nguồn trước khi xử lý khác biệt schema/nhãn.

### 7.3. Chọn tập con có kiểm soát

Đề xuất để tiết kiệm thời gian, chưa phải kích thước sau audit:

- Khoảng 6.000 tài liệu train để học trọng số NER và 1.000 validation riêng từ official train để chọn checkpoint/phát triển rules; hai tập không trùng nhau.
- Khoảng 1.000 tài liệu từ official test làm benchmark cuối sau khi khóa engine.
- Lấy mẫu có seed cố định, kiểm tra độ phủ ba loại entity và tài liệu không có entity mục tiêu.
- Không chỉ chọn câu ngắn/dễ hoặc tài liệu có entity đã được model phát hiện.
- Giữ một mẫu ngẫu nhiên để tính kết quả chính; dùng thêm tập ca khó riêng, không trộn thành metric chính.
- Các số N thật lấy từ manifest sau audit; không đảm bảo trước tỷ lệ loại thực thể.
- Giữ official split nếu có; nếu cần phân nhóm chống trùng thì ghi rõ thay đổi.

Training từ đầu là P0. Nếu làm thêm fine-tune pretrained thì phải ghi thành một model khác và cũng chỉ chọn checkpoint bằng validation.

## 8. Audit dữ liệu và mapping nhãn

### 8.1. Các bước bắt buộc trước benchmark

1. Ghi source URL, revision, hash, license và ngày lấy dữ liệu.
2. Liệt kê raw labels, số lượng từng loại, số entity mỗi tài liệu.
3. Kiểm tra `0 <= start < end <= len(text)`.
4. Đối chiếu substring với annotation nếu dataset có giá trị nguyên văn.
5. Xác định rõ offsets của nguồn là code point hay đơn vị khác; không phỏng đoán.
6. Tìm duplicate text và kiểm tra giao nhau giữa development/test.
7. Kiểm tra nested/overlapping spans và annotation không đúng boundary.
8. Cách ly bản ghi lỗi, ghi lý do; không tự sửa để làm model có vẻ chính xác hơn.
9. Xuất audit và mapping version trước khi chạy benchmark cuối.

### 8.2. Canonical labels

Không hardcode tên raw label trước khi đọc schema thật.

| Nhãn app | Nhóm nguồn sẽ được đối chiếu | Lưu ý |
|---|---|---|
| PERSON | Tên người hoặc các thành phần tên có annotation rõ | Quy định tên đầy đủ hay từng thành phần trước khi chấm |
| EMAIL | Địa chỉ email | Phân biệt địa chỉ email với username hoặc URL |
| PHONE | Điện thoại | Không tự gom mọi dãy số vào PHONE |

Nếu nguồn tách first/last name, chỉ ghép các span khi xác minh đó là các phần tên liên tiếp và chỉ cách bằng separator được phép. Không ghép dựa trên việc có vẻ cùng một người.

Lưu mapping và boundary policy bằng file JSON/YAML có version. Nếu không thể ánh xạ tin cậy một raw label, loại label đó khỏi phạm vi đánh giá và công bố rõ.

### 8.3. Nhãn ngoài P0

Dataset có thể chứa nhiều loại thông tin khác. App chưa hỗ trợ không có nghĩa chúng không nhạy cảm.

- Chỉ báo metric cho ba nhóm đã công bố.
- Giữ annotation ngoài P0 trong dữ liệu audit để kiểm tra lỗi nhầm loại.
- Dự đoán PHONE sai lên một mã định danh ngoài P0 vẫn có thể là false positive PHONE; không âm thầm bỏ lỗi đó.
- Tài liệu không có gold entity P0 vẫn cần có trong benchmark để đo false positives.

## 9. Xử lý văn bản và bảo toàn vị trí

### 9.1. Không dùng preprocessing phá văn bản

Trong P0, detector chạy trên **chuỗi nguyên bản nhận được**. Không lowercase toàn văn, xóa dấu câu, xóa số, HTML-unescape hoặc chuẩn hóa Unicode rồi dùng offsets lên bản gốc.

Nếu cần matching không phân biệt hoa/thường, dùng rule có cờ phù hợp hoặc khóa so sánh riêng. Nếu sau này tạo bản normalized có thay đổi chiều dài, phải có bảng ánh xạ offsets; chưa cần cho MVP.

Giữ nguyên newline và whitespace. Chỉ dùng trim để kiểm tra đầu vào toàn khoảng trắng, không trim chuỗi thật trước khi trả span.

### 9.2. Quy ước Unicode giữa backend và browser

Python index chuỗi theo code point; JavaScript thường thao tác string theo UTF-16 code unit. Emoji và một số ký tự có thể làm lệch highlight nếu dùng index trực tiếp.

**Chốt contract:** backend trả code point offsets, nửa mở.

Frontend xây bảng chuyển code point → UTF-16 để cắt/render đúng, hoặc xử lý qua mảng code point rồi ghép lại. Không dùng trực tiếp `string.slice(start,end)` với offset Python nếu chưa chuyển đổi.

Có test bắt buộc cho emoji trước tên người, ký tự có dấu, newline, ký tự ngoài BMP và chuỗi kết hợp dấu. Count giới hạn đầu vào cũng dùng code point ở hai phía.

### 9.3. Rendering

Render nguyên văn thành các đoạn text an toàn và span highlight. Không dùng HTML do người dùng cung cấp. Không để tính năng markdown, URL preview hoặc auto-fetch làm gửi nội dung đi ngoài.

Textarea nhập liệu và bản highlight read-only là hai vùng riêng, tránh làm rich-text editor phức tạp ngay trong MVP.

## 10. Detectors và quy tắc hợp nhất

### 10.1. EMAIL

- Regex email đủ dùng cho email phổ biến, chưa hứa hỗ trợ mọi biến thể RFC hoặc email bị viết né.
- Boundary không ăn dấu chấm cuối câu, ngoặc hoặc dấu phẩy.
- Không biến một domain độc lập thành email.
- Ghi rule ID và giải thích “khớp mẫu email”.

### 10.2. PHONE

- Nhận dạng định dạng quốc tế hoặc các dạng có separator/ngữ cảnh rõ.
- Ràng buộc số chữ số và loại các mẫu ngày/giờ hiển nhiên.
- Số điện thoại viết liền không có ngữ cảnh có thể bị nhầm với ID; hiển thị để người dùng rà soát.
- Không gọi API xác minh số, không tra cứu chủ thuê bao.
- Chốt tập định dạng được hỗ trợ từ development và ghi trong model card.

Không đặt mục tiêu hỗ trợ mọi số điện thoại trên thế giới trong P0. Không dùng regex quốc gia cụ thể rồi đánh giá như detector toàn cầu.

### 10.3. Model NER tự train

- Load model-best đã học PERSON, EMAIL và PHONE từ đầu trên dataset dự án.
- PERSON chủ yếu do NER tạo candidate. EMAIL/PHONE có thể do NER, regex hoặc cả hai tạo candidate.
- Nếu hai nguồn tạo cùng span thì gộp provenance; không ghi candidate regex thành dự đoán NER.
- Inference phải dùng tokenizer/config của checkpoint. Không thay tokenizer sau khi train.
- Tên hiếm, chữ viết thường và tên ngoài miền là ca khó cần đưa vào error analysis.
- `doc.ents` không mặc định cung cấp xác suất chuẩn hóa cho từng entity; không bịa confidence để hiển thị.

Tài liệu: [spaCy training](https://spacy.io/usage/training), [rule-based matching](https://spacy.io/usage/rule-based-matching). Pipeline English pretrained chỉ dùng làm baseline nếu cần.

### 10.4. Hợp nhất và xử lý overlap

Quy tắc phải deterministic, dùng chung ở app và evaluator:

1. Loại duplicate có cùng start/end/label, gộp provenance.
2. EMAIL/PHONE hợp lệ được ưu tiên hơn PERSON nằm hoàn toàn bên trong chúng.
3. Trong cùng loại, span bao phủ dài hơn được ưu tiên nếu overlap.
4. Nếu hai loại có overlap không giải thích được, chọn theo priority đã khóa và trả warning; giữ candidate gốc trong trace kỹ thuật.
5. Kết quả được sort theo start và không có span chồng lấp.
6. Không tự tạo một vùng lớn che cả câu chỉ để xử lý overlap.

Kiểm tra rõ trường hợp “John” xuất hiện trong `john@example.com`, phone trong URL và hai detector cùng tìm ra một vị trí.

## 11. Thay thế nhất quán và giới hạn danh tính

### 11.1. Chính sách placeholder

- PERSON → [PERSON_1], [PERSON_2]…
- EMAIL → [EMAIL_1], [EMAIL_2]…
- PHONE → [PHONE_1], [PHONE_2]…
- Chỉ thay các span được người dùng chọn.
- Tạo numbering theo thứ tự xuất hiện đầu tiên trong tập resolved spans, trước khi lọc checkbox, để bật/tắt không làm đổi toàn bộ ID.
- Nếu bản gốc đã chứa chuỗi giống placeholder, bỏ qua số đó để tránh gây hiểu nhầm.
- Không tạo liên kết giữa tài liệu hay giữa người dùng.

### 11.2. Khóa đối chiếu giá trị

| Loại | Quy tắc khóa trong cùng tài liệu |
|---|---|
| PERSON | Casefold + chuẩn hóa khoảng trắng của chính substring; giữ nguyên bản gốc khi hiển thị |
| EMAIL | Giữ local-part, chuẩn hóa domain về lowercase; không giả định mọi local-part đều case-insensitive |
| PHONE | Bỏ separator để so sánh chữ số; không tự suy ra mã quốc gia |

Đây là so sánh chuỗi theo quy tắc, không phải entity linking. “John” và “John Smith” không tự gộp; hai người có cùng chuỗi tên cũng có thể bị dùng chung placeholder. Model card phải nói rõ giới hạn này.

### 11.3. Thao tác thay thế

Dựng output bằng cách nối các đoạn nguyên bản và placeholder theo offsets tăng dần, hoặc thay từ phải sang trái. Không dùng replace toàn chuỗi vì có thể thay cả đoạn không được chọn hoặc làm lệch vị trí.

Phần văn bản ngoài span được chọn phải giữ nguyên, kể cả whitespace/newline. Đây là một điều kiện nghiệm thu độc lập với chất lượng NER.

### 11.4. Masking không đồng nghĩa anonymization hoàn chỉnh

Trong app, dùng từ “thay thế thông tin” hoặc “bản đã che”. Không tuyên bố không thể tái nhận diện.

Không có nút “giải mã” trong MVP. Mapping tồn tại tạm trong phiên xử lý để tạo placeholder; không export hay persist mặc định. Việc lưu mapping sẽ làm tăng khả năng đối chiếu về dữ liệu gốc.

## 12. Cấu trúc UI/UX

Hai trang:

1. **Workspace** — `/workspace`: nhập → phát hiện → rà soát → xuất bản đã thay thế.
2. **Cách hoạt động & đánh giá** — `/evaluation`: phạm vi detector, dữ liệu, metric và ví dụ sai.

Mở app vào Workspace. Không có landing page nhiều hiệu ứng hoặc dashboard trước ô nhập.

### 12.1. Luồng người dùng

Dán nội dung → bấm Phát hiện → xem highlight và checklist → chọn phần cần thay → xem preview → tự rà soát → copy/download.

Nếu sửa input, kết quả cũ hết hiệu lực. Không dùng offsets của bản cũ lên bản mới.

### 12.2. Ngôn ngữ UI

- UI tiếng Việt; mẫu văn bản tiếng Anh.
- “Phát hiện thông tin” thay vì “Quét an toàn”.
- “Không phát hiện trong phạm vi hỗ trợ” thay vì “Không có PII”.
- “Đã thay 7 lần xuất hiện” thay vì “Đã loại 100% dữ liệu nhạy cảm”.
- “Nguồn phát hiện: quy tắc email / NER tự train” thay vì confidence giả.
- Footer ngắn: “Hỗ trợ PERSON, EMAIL, PHONE trong văn bản tiếng Anh. Hãy rà soát trước khi chia sẻ.”

## 13. Workspace — wireframe

```text
Privacy Slate                       Workspace | Cách hoạt động & đánh giá

Rà soát thông tin cá nhân trước khi chia sẻ
[Chọn ví dụ: Email hỗ trợ | Hội thoại | Trường hợp dễ nhầm]

┌────────────────────────────────┬──────────────────────────────────┐
│ Văn bản gốc                    │ Bản xem trước                    │
│ [Textarea / bản có highlight]  │ [Văn bản với placeholder]        │
│                                │                                  │
│ Bộ đếm ký tự                  │ Đã thay: … lần xuất hiện         │
│ [Phát hiện thông tin] [Xóa]    │ [Sao chép bản đã che] [Tải TXT]  │
└────────────────────────────────┴──────────────────────────────────┘

Thông tin được phát hiện
[Chọn tất cả] [Bỏ chọn]      [Tên người] [Email] [Điện thoại]
[✓] PERSON   John Smith       2 lần     Nguồn: NER
[✓] EMAIL    john@example.com 1 lần     Nguồn: regex
    [Mở từng lần xuất hiện và chọn riêng]

[Lựa chọn chỉ có tác dụng với văn bản hiện tại]
```

### 13.1. Chi tiết thành phần

- Textarea có label, placeholder một câu và count code point.
- Nút phân tích disabled khi input rỗng/toàn khoảng trắng.
- Bản highlight là view read-only, có thể chuyển lại chế độ chỉnh sửa.
- Click một entity trong danh sách cuộn tới span tương ứng.
- Hiển thị unique value theo nhóm, nhưng cho mở từng occurrence để chọn riêng.
- Preview cập nhật từ tập span được chọn, không tự phân tích lại.
- Copy chỉ copy output, không kèm raw text, mapping hay metadata.
- Nếu người dùng bỏ chọn một entity, hiển thị số lần đang giữ lại cạnh preview.
- Reset xóa input, candidates, selection, output và dữ liệu tạm trong frontend.
- Không có số “độ an toàn” tự đặt hoặc phần trăm sạch PII.

### 13.2. Hai cột trên desktop, một cột trên mobile

Desktop khoảng 50/50, vùng danh sách ở dưới. Mobile xếp input → danh sách → preview. Với văn bản dài, mỗi view có vùng scroll dễ nhìn và điều hướng về entity.

Không bắt người dùng mở một trang khác để biết nội dung sắp được copy là gì.

## 14. Trạng thái và các tình huống UI

| Trạng thái | Hành vi |
|---|---|
| Chưa nhập | Có hướng dẫn và ví dụ tự viết |
| Đang phát hiện | Loading trên nút; giữ nội dung, aria-live báo tiến độ |
| Có kết quả | Hiện span/checklist, tạo preview ban đầu với tất cả entity được chọn |
| Không phát hiện | Vẫn cho xem/copy nguyên văn nhưng ghi rõ chưa xác nhận sạch thông tin |
| Một số entity bị bỏ chọn | Preview giữ nguyên các span đó và có cảnh báo ngắn |
| Input thay đổi | Ẩn/đánh dấu output hết hạn; phải phân tích lại |
| Engine chưa sẵn sàng | Thông báo 503 thân thiện; không tự tải model trong request |
| Sai giới hạn | Báo tại form, không cắt input âm thầm |
| Request thất bại | Giữ input, cho thử lại, không dùng output giả |
| Copy thất bại | Cho chọn output thủ công; không báo thành công giả |
| Phát hiện overlap | Có trace/warning; không làm highlight chồng lỗi |

Dùng AbortController hoặc request ID để response cũ không ghi đè kết quả của input mới.

Output đang hiện phải gắn với document hash/phiên bản input. Clipboard không thể được xóa đáng tin sau khi app đã copy; nút Reset chỉ xóa trạng thái app, không hứa xóa clipboard hệ điều hành.

## 15. Thiết kế trực quan và accessibility

| Hạng mục | Quyết định |
|---|---|
| Phong cách | Workspace soạn thảo gọn, nền sáng, ưu tiên đọc văn bản |
| Màu | Indigo cho hành động; ba màu pastel có nhãn PERSON/EMAIL/PHONE |
| Typography | System font hỗ trợ tiếng Việt, body 16 px, line height khoảng 1,6 |
| Layout | Max width khoảng 1.200–1.280 px; không ép văn bản thành nhiều card |
| Spacing | Thang 4/8/12/16/24/32 |
| Tương tác | Focus rõ, label thật, hover/selected/disabled khác nhau |
| Chuyển động | Chỉ phản hồi trạng thái nhẹ; không cần animation trang trí |

Không dùng màu làm dấu hiệu duy nhất: span phải có loại hoặc tooltip truy cập được. Checklist dùng được bằng bàn phím. Copy/reset có thông báo screen reader. Không tự di chuyển focus sau mỗi lần preview cập nhật.

Trong chế độ đã che, tooltip không tự lộ raw value cho người đang chia sẻ màn hình. Vùng raw vẫn có thể đọc trong phiên; người trình bày phải biết rõ đang ở view nào.

## 16. Trang cách hoạt động và đánh giá

### 16.1. Nội dung cần có

- Ba nhóm được hỗ trợ và ví dụ.
- Pipeline: regex + PERSON NER → span resolution → lựa chọn → placeholder.
- Checkpoint NER tự train, rule version và nguồn dataset.
- Config, số epoch, learning curve và tiêu chí chọn checkpoint bằng validation.
- Bảng precision/recall/F1 từng loại và micro tổng.
- Số tài liệu test, số gold entity từng loại và cách lấy mẫu.
- Ca FP, FN và lỗi boundary.
- Kết quả benchmark của detector **trước** thao tác chỉnh checkbox của người dùng.
- Các giới hạn: dữ liệu synthetic, tiếng Anh, alias, thông tin ngoài P0.

### 16.2. Không có metric thì hiển thị thế nào?

Hiển thị “Chưa có báo cáo đánh giá”. Không lấy một điểm benchmark công khai của spaCy hoặc một model khác làm kết quả Privacy Slate.

Tách kết quả NER-only tự train và hybrid NER + regex. Baseline pretrained nếu có phải ghi tên/version riêng. Không lấy hybrid F1 làm NER-only F1 hoặc mô tả baseline như model nhóm đã huấn luyện.

## 17. Tech stack

| Lớp | Đề xuất | Ghi chú |
|---|---|---|
| Frontend | React + TypeScript + Vite | Workspace tương tác và types rõ |
| Styling | Tailwind CSS + CSS variables | Token màu/spacing; không làm theme system |
| Routing | React Router | Hai trang |
| Icons | Lucide React | Một bộ icon |
| HTTP | fetch + AbortController | Không cần thêm Axios |
| Backend | FastAPI + Pydantic + Uvicorn | Contract chặt cho text và span |
| NLP | spaCy NER + checkpoint tự train | Học ba loại entity từ đầu; load model-best trên CPU |
| Training GPU | Thinc + CuPy/CUDA runtime tương thích | RTX 3050 4 GB; khóa dependencies sau preflight |
| Rules | Python re + rule config có version | EMAIL/PHONE |
| Dataset/eval | pandas, NumPy, scripts Python | Không cần HF dataset loader trong runtime phục vụ |
| Tests | pytest; Vitest/Testing Library; một luồng Playwright | Đặc biệt offsets và không làm mất text |
| Persistence | JSON cho config/metrics; model package cài sẵn | Không database nội dung người dùng |

Chọn Python 3.12 để khởi đầu với thư viện NLP; xác nhận tương thích spaCy/model khi scaffold và khóa phiên bản. Node LTS phù hợp Vite tại thời điểm cài. Không ghi “latest” vào môi trường đã dùng để chấm benchmark.

Không cần scikit-learn trong inference chính. Nếu không có checkpoint tự train tương thích, startup fail rõ; không âm thầm chuyển sang regex-only hoặc pretrained mà vẫn hiện tên model của nhóm.

## 18. Kiến trúc và lưu trữ

### 18.1. Luồng offline

Dataset có license/revision rõ → audit/mapping → train/validation/test manifest → train NER từ đầu → chọn checkpoint và rule bằng validation → khóa engine → benchmark NER-only/hybrid → metrics/model card.

### 18.2. Luồng online

Browser → API local → regex + NER → resolved spans → browser checklist → API render → output → clipboard/TXT.

P0 dùng backend để render lại từ raw text và span lựa chọn, frontend dùng kết quả đó làm output cuối. Debounce/explicit update hợp lý; nếu dùng preview render frontend phải có cùng contract và parity tests với backend, chưa bắt buộc cho MVP.

Backend không giữ session text. Mỗi request render kèm raw text và span đã chọn; kiểm tra hash và offsets, không nhận một output có sẵn rồi gọi nó là đã che.

### 18.3. Local-first nghĩa là gì?

Đường demo chính là frontend + backend cùng chạy trên laptop, không gọi dịch vụ NLP/LLM bên ngoài. Khi mở qua hosting công khai, raw text được gửi tới server hosting để xử lý; không được quảng bá như “mọi thứ ở trong browser”.

- Không log body request/response hay raw text vào console.
- Không localStorage/IndexedDB cho nội dung.
- Không analytics, session replay hoặc error report đính kèm payload.
- Response chứa raw/mapping không được cache; cấu hình no-store cho endpoint xử lý.
- Không lưu nội dung khi exception.
- Model tải/cài trước demo, không download theo request.

Không cần phát triển một checklist bảo mật doanh nghiệp; những quy tắc trên trực tiếp phục vụ giá trị bảo vệ dữ liệu của app.

### 18.4. Cấu trúc repo dự kiến

Đây là thiết kế đích. Cấu trúc đã triển khai và trạng thái hiện tại nằm trong `README.md`; cấu hình training thực tế dùng `configs/ner_training.json`, spaCy ghi `config.cfg` trong từng checkpoint. Không tạo file metrics/error examples trước khi có kết quả thật.

```text
D:/Documents/NLP/
  plan.md
  plan_inbox_lens.md
  privacy-slate/
    plan.md                          # kế hoạch chính của dự án
    README.md
    frontend/
      src/
        app/
        pages/Workspace.tsx
        pages/Evaluation.tsx
        components/DocumentInput.tsx
        components/HighlightedText.tsx
        components/EntityReview.tsx
        components/MaskedPreview.tsx
        lib/api.ts
        lib/offsets.ts
      tests/
    backend/
      app/
        main.py
        schemas.py
        nlp/
          detectors.py
          span_resolver.py
          pseudonymizer.py
          identity_keys.py
        api/
      scripts/
        fetch_dataset.py
        audit_dataset.py
        prepare_benchmark.py
        prepare_training.py
        train_ner.py
        check_gpu.py
        evaluate.py
      tests/
    configs/
      ner_training.cfg
      entity_mapping.json
      rules.json
      evaluation_profile.json
    data/
      raw/
      benchmark/
      demo/
    artifacts/
      ner/
        model-best/
        model-last/
        training_history.json
        training_environment.json
      split_manifest.json
      dataset_manifest.json
      engine_manifest.json
      metrics.json
      error_examples.json
    reports/
      dataset_card.md
      model_card.md
    docs/
      demo_script.md
```

Không sửa notebook cũ thành web server. Chỉ tái sử dụng kiến thức/hàm phù hợp sau khi kiểm tra mục tiêu và offsets.

## 19. API contract

Prefix `/api/v1`.

| Endpoint | Input | Output |
|---|---|---|
| GET /health | Không | ready, engine_version, supported_types |
| POST /analyze | text | document_hash, spans, warnings, engine_version |
| POST /render | text, document_hash, selected spans/IDs theo contract | masked_text, counts, warnings |
| GET /evaluation | Không | metrics + dataset/engine manifest rút gọn |
| GET /examples | Không | Ví dụ synthetic tự viết, purpose |

### 19.1. Entity schema

- `id`: ID xác định được từ document hash, label và offsets.
- `start`, `end`: code point, nửa mở.
- `label`: PERSON/EMAIL/PHONE.
- `detector`, `rule_id` nếu có, `engine_version`.
- `group_key`/group ID tạm cho các lần xuất hiện cùng chuỗi.
- `confidence`: null nếu không có đại lượng được định nghĩa/kiểm chứng.
- Raw value có thể frontend tự lấy theo offsets, không cần trả lặp toàn bộ giá trị trong nhiều field.

### 19.2. Render request không có trạng thái server

Có hai cách, chọn **một** khi scaffold:

- Gửi resolved spans đầy đủ và selected IDs; backend xác thực boundary, allowed label, substring và non-overlap. Đây là thao tác thay vùng văn bản, không chứng nhận detector đã tìm ra mọi vùng đó.
- Hoặc backend phân tích lại cùng input để xác nhận IDs, đổi lại tốn thêm inference.

MVP ưu tiên cách thứ nhất để tránh lưu dữ liệu và chạy model nhiều lần. Người dùng kiểm soát văn bản của mình; không cần biến endpoint render thành một chứng nhận an toàn.

Giới hạn text 10.000 code point, body tối đa dự kiến 256 KB và số span tối đa 500. Kiểm tra cả text và body vì người dùng có thể gửi span metadata rất lớn. Không cắt span/text âm thầm.

### 19.3. Lỗi

- 422: kiểu, range, label hoặc overlap không hợp lệ.
- 413: payload vượt giới hạn.
- 409: document hash không khớp phiên bản input.
- 503: model/engine chưa sẵn sàng.
- 200 với spans rỗng: không tìm thấy trong phạm vi hỗ trợ.

Error response không echo raw text và không chứa stack trace có nội dung người dùng.

## 20. Kế hoạch đánh giá

### 20.1. Tách detector và renderer

**Detector:** có tìm đúng loại và đúng vị trí không?  
**Renderer:** với spans đã chọn, có thay đúng và giữ nguyên phần còn lại không?

Không dùng việc renderer thay được một email mẫu để tuyên bố NER có chất lượng tốt. Không lấy kết quả sau người dùng sửa làm metric model.

### 20.2. Chỉ số chính

Exact entity match: một dự đoán là TP khi start, end và label đều đúng. Ghép một-một để duplicate prediction không được tính hai lần.

- Precision = TP / (TP + FP).
- Recall = TP / (TP + FN).
- F1 từ precision/recall.
- Báo theo PERSON, EMAIL, PHONE và micro tổng.
- Gold/predicted count phải hiện kèm; loại có 0 gold ghi N/A thay vì suy diễn thành thành tích.

Overlap/partial match chỉ là metric phụ cho lỗi boundary, không thay exact-F1 trong tiêu đề.

Không báo token accuracy làm chỉ số chính vì phần lớn ký tự/token là ngoài thực thể.

### 20.3. Chỉ số hỗ trợ về việc che thông tin

Khi toàn bộ resolved spans được chọn:

- Tỷ lệ gold P0 span có ký tự còn nguyên vì bị bỏ sót.
- Tỷ lệ tài liệu có ít nhất một gold P0 span chưa được che hết.
- Số đoạn không phải gold nhưng bị che nhầm.
- Kiểm tra ký tự ngoài selected spans không đổi.

Những chỉ số này chỉ nói về phạm vi P0 và annotation của benchmark, không gọi là “tỷ lệ bảo mật”.

Không đánh giá bằng cách tìm raw value bất kỳ trong output: cùng chuỗi có thể xuất hiện ở vị trí không được chọn. Cần kiểm tra theo alignment/offsets để phân biệt bỏ sót với chủ động giữ lại.

### 20.4. So sánh baseline

- B0: regex-only — EMAIL/PHONE; PERSON không được giả định có khả năng.
- B1: NER tự train, chưa thêm regex — đo năng lực model học từ dữ liệu.
- B2: NER tự train + regex — engine phục vụ app.
- B3 tùy chọn: pretrained spaCy PERSON + cùng regex — baseline ngoài, ghi tên/version riêng.

Tất cả dùng cùng test subset/mapping/boundary policy. B0 có recall PERSON bằng 0 nếu có gold PERSON, không bỏ PERSON khỏi bảng tổng để làm baseline trông cao hơn.

### 20.5. Ca khó phải có

- Tên đầy đủ xuất hiện nhiều lần, tên viết thường, tên giống địa danh/từ thường.
- Tên nằm trong email, dấu chấm/dấu phẩy ngay sau email.
- Số điện thoại có dấu +, separator; ID hoặc ngày nhìn giống số điện thoại.
- Emoji đứng trước entity, CRLF/newline, Unicode ngoài BMP.
- Chuỗi placeholder đã có sẵn trong input.
- “John” và “John Smith” không tự merge.
- Một số occurrence được chọn, occurrence cùng giá trị khác bị bỏ chọn.
- Văn bản có thông tin nhạy cảm ngoài P0 để minh họa giới hạn.

Ca synthetic tự viết là tập kiểm tra hành vi riêng, không gộp với benchmark để nâng metric.

### 20.6. Mốc chất lượng

Mục tiêu bắt buộc về tính đúng của phần mềm:

- Span valid/non-overlap sau resolver.
- Offsets và highlight đúng ở các ca Unicode đã định nghĩa.
- Renderer giữ nguyên toàn bộ phần ngoài selected spans.
- Đổi input làm kết quả cũ hết hiệu lực.
- Không có fallback giả về model confidence hoặc metric.

Mục tiêu phát hiện sẽ được chốt sau baseline trên development; chưa đặt một F1 tổng tùy ý rồi cam kết đạt. Nếu PERSON yếu phải báo đúng, thử cải tiến có kiểm soát hoặc thu hẹp thông điệp, không chỉ bỏ ca khó.

Mục tiêu hiệu năng ban đầu: đoạn 1.000–3.000 ký tự khoảng 1–2 giây sau warm-up. Đã đo HTTP hybrid trên CPU: 1.000 ký tự p50/p95 24,46/48,29 ms; 3.000 ký tự 58,80/76,79 ms. Điều kiện single-client/synthetic và máy nằm trong `reports/latency.md`; không suy diễn thành SLA mọi workload.

## 21. Kế hoạch kiểm thử phần mềm

Các mục dưới đây đã được đối chiếu với các bộ test và bằng chứng trong `reports/final_verification.json`. Phân biệt correctness phần mềm với chất lượng phát hiện của model.

### 21.1. Unit/integration

- Regex boundary; resolver duplicate/overlap và priority.
- Identity key và placeholder ổn định khi toggle checkbox.
- Placeholder không va chạm chuỗi có sẵn.
- Render từ offsets thay vì replace toàn chuỗi.
- Input limit và offset code point/UTF-16.
- API render/preview parity nếu có hai renderer.
- Engine manifest mismatch và model thiếu.
- No raw payload trong log lỗi.
- Request cũ không ghi đè kết quả mới.

### 21.2. E2E tối thiểu

1. Dán ví dụ → analyze → bỏ chọn một occurrence → preview → copy đúng output.
2. Sửa input → không thể copy một output cũ như output hiện hành → analyze lại.
3. Không có entity → thông báo đúng, không hiện “an toàn”.
4. Bàn phím sử dụng được checklist, drawer và nút export.

Khi kiểm thử clipboard thất bại hoặc bị browser chặn, UI có fallback để người dùng chọn và copy text.

## 22. Lộ trình triển khai

Giả định 1–3 sinh viên, 8–10 ngày làm việc; các con số là ước lượng.

| Giai đoạn | Việc chính | Mốc hoàn thành |
|---|---|---|
| Ngày 1 | Scope, wireframe, schema/offset contract | Một bộ types và luồng chính đã thống nhất |
| Ngày 2 | GPU preflight; audit, mapping, tạo split và regex baseline | Môi trường GPU xác minh, DocBin và manifest không trùng split |
| Ngày 3 | Smoke training GPU rồi train NER; làm resolver/renderer | Checkpoint, training log, thời gian/VRAM và renderer đúng |
| Ngày 4–5 | Chọn checkpoint theo validation; nối Workspace với model | Luồng dọc dùng checkpoint tự train |
| Ngày 6 | Khóa model/rules, benchmark NER-only và hybrid | Test metrics thật, learning curve và phân tích lỗi |
| Ngày 7 | Trang đánh giá, states, reset/export | Hai trang và các lỗi chính đầy đủ |
| Ngày 8 | Unicode/overlap/E2E/accessibility | Các ca correctness quan trọng đạt |
| Ngày 9–10 | Đóng gói, README, demo/rehearsal | Chạy offline sau cài đặt, không cần tải model lúc demo |

Chốt mapping và rule trên development trước benchmark cuối. Các bước dữ liệu và backend có thể xen kẽ nhưng không dùng test để quyết định rule.

### 22.1. Nếu có ba thành viên

- A: NLP, dataset mapping, benchmark, model card.
- B: FastAPI, span resolver, pseudonymizer và unit tests.
- C: React workspace, offset conversion, accessibility, E2E và demo.
- Cùng rà API/types từ đầu; cùng kiểm tra ca bỏ sót/thay nhầm.

### 22.2. Cắt giảm nếu thiếu thời gian

Giữ nhập text, ba detectors, checklist, preview, copy và bảng đánh giá tối thiểu. Bỏ TXT import, batch, fine-tune pretrained và thêm nhiều loại PII trước. Không bỏ training bắt buộc, kiểm tra offsets hoặc nguồn dataset để đổi lấy hiệu ứng UI.

## 23. Kịch bản demo 7–8 phút

| Thời gian | Thao tác | Ý cần trình bày |
|---|---|---|
| 0:00–0:45 | Nêu tình huống dán email vào AI | Vì sao cần rà soát trước khi chia sẻ |
| 0:45–1:45 | Phân tích email synthetic có tên/email/phone | Information extraction và span |
| 1:45–2:45 | Click entity, xem nguồn detector | Regex khác NER theo ngữ cảnh |
| 2:45–3:30 | Tên xuất hiện nhiều lần | Placeholder nhất quán, không phải coreference |
| 3:30–4:15 | Bỏ chọn một occurrence, xem output | Người dùng kiểm soát phần thay thế |
| 4:15–5:00 | Copy hoặc TXT | Sản phẩm tạo ra đầu ra dùng được |
| 5:00–6:00 | Ca emoji/overlap hoặc một false positive | Tính đúng offsets và giới hạn |
| 6:00–7:00 | Nguồn dataset, bảng P/R/F1 từng loại | Đánh giá có ground truth |
| 7:00–8:00 | Ca bỏ sót và thông tin ngoài P0 | Không bảo đảm ẩn danh hoàn toàn |

Tất cả dữ liệu trình diễn là synthetic hoặc được phép dùng; không cần đưa thông tin cá nhân thật vào buổi demo. Không âm thầm sửa tên được model bỏ sót trước khi công bố metric.

### Câu hỏi cần trả lời được

1. Vì sao chọn NER thay vì document classification?
2. Vì sao không lowercase/xóa số như bài preprocessing trước?
3. Model được khởi tạo/huấn luyện thế nào, dữ liệu nào dùng để học và vì sao chọn checkpoint này?
4. EMAIL/PHONE regex có thể sai ở đâu?
5. Vì sao emoji có thể gây lệch highlight?
6. TP ở mức entity được định nghĩa thế nào?
7. Cùng một tên hai lần có đồng nghĩa cùng người không?
8. Tại sao output đã che chưa đồng nghĩa ẩn danh hoàn chỉnh?
9. Nếu public deploy, văn bản được gửi tới đâu?
10. Dataset tổng hợp khác dữ liệu người dùng thật thế nào?

## 24. Definition of Done và bàn giao

### MVP đã đạt — đối chiếu bằng report và checkpoint

- [x] Phân tích text thật bằng hybrid engine, không có output hardcode.
- [x] Có training NER từ đầu với config, train loss, validation F1 và checkpoint thật.
- [x] GPU được preflight, ghi device/runtime/VRAM; không fallback CPU âm thầm.
- [x] Checkpoint GPU inference trên CPU; parity ordered spans khớp 1.004/1.004.
- [x] App load model-best tự train; checkpoint gắn với split manifest và tiêu chí lựa chọn.
- [x] Báo cáo NER-only và hybrid trên cùng test; không dùng pretrained weights.
- [x] Chỉ hỗ trợ đúng các loại/ngôn ngữ đã ghi trên UI.
- [x] Highlights theo code point contract đúng cả Unicode.
- [x] Chọn/bỏ từng span, numbering ổn định và preview không dùng kết quả cũ.
- [x] Renderer giữ nguyên phần ngoài span được chọn.
- [x] Copy/download chỉ đưa bản đã chọn thay thế, không kèm mapping.
- [x] Không lưu nội dung lâu dài, không log payload.
- [x] Engine/rule/dataset version và metrics liên kết; mismatch được đánh dấu stale.
- [x] Có audit label mapping và bảng precision/recall/F1 thật.
- [x] Có ví dụ FP/FN và không tuyên bố “an toàn 100%”.
- [x] Có README, hướng dẫn, script nói 7–8 phút, Q&A, lockfiles và bundle/checksum.
- [x] Demo production trên CPU-only khi external network bị chặn ở worker/browser; không tắt adapter Windows.

Bằng chứng: `reports/final_verification.json`, `cpu_gpu_parity.json`, `production-offline-e2e.json`, `offline_runtime_environment.json`, `latency.json`, cùng các test report và inventory của release.

### Bộ bàn giao

Source frontend/backend; rules/mapping; scripts prepare/train/evaluate; training config/log và model-best/model-last; split manifest; engine manifest; dataset/model card; test correctness; ví dụ synthetic; README và demo script.

Không mặc định commit toàn dataset lớn. Commit metadata/citation, downloader và subset được phép phân phối theo license đã xác minh. Giữ model package/license theo nguồn.

## 25. Sản phẩm tham khảo và nguồn kỹ thuật

### 25.1. Tham khảo sản phẩm

Presidio là nguồn kỹ thuật chính để học cách phối hợp recognizer/rule/NLP và tách phát hiện khỏi thay thế. Không coi stars GitHub là rating người dùng, không chuyển rating của Clean Email/Proofpoint trong đề tài cũ sang Privacy Slate.

Nếu làm phần nghiên cứu thị trường sâu hơn, chỉ thêm rating của đúng sản phẩm privacy/redaction sau khi kiểm tra nguồn và ngày. Kế hoạch này không bịa số review hoặc tuyên bố Privacy Slate tốt hơn một sản phẩm thương mại.

### 25.2. Nguồn bên ngoài đã đọc

| Nguồn | Vai trò |
|---|---|
| [OWASP Sensitive Information Disclosure 2026](https://genai.owasp.org/llm2026/llm022026-sensitive-information-disclosure/) | Bối cảnh nhu cầu |
| [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) | Dataset chính |
| [Dataset README](https://huggingface.co/datasets/nvidia/Nemotron-PII/raw/main/README.md) | Schema, license, split theo nguồn công bố |
| [AI4Privacy 200k README](https://huggingface.co/datasets/ai4privacy/pii-masking-200k/raw/main/README.md) | Nguồn tham khảo, license chưa kết luận trong plan |
| [spaCy training](https://spacy.io/usage/training) | Huấn luyện NER từ đầu, config và checkpoint |
| [spaCy installation](https://spacy.io/usage), [CuPy installation](https://docs.cupy.dev/en/stable/install.html) | Môi trường GPU và CUDA runtime tương thích |
| [spaCy English pipelines](https://spacy.io/models/en) | Baseline pretrained đối chiếu |
| [spaCy rule-based matching](https://spacy.io/usage/rule-based-matching) | Phối hợp rules và model |
| [Presidio](https://presidio.dataprivacystack.org/) | Thiết kế recognizer và thay thế |
| [FastAPI](https://fastapi.tiangolo.com/) | API |
| [React TypeScript](https://react.dev/learn/typescript) | UI và contract |
| [Vite](https://vite.dev/guide/) | Dev/build frontend |

Nguồn dữ liệu/giấy phép lấy từ card được kiểm tra ngày 01/12/2026; lúc implement cần lưu revision, không chỉ ghi đường dẫn main luôn thay đổi.

### 25.3. Tài liệu học phần làm căn cứ

- Bài preprocessing (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Bài biểu diễn văn bản (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Bài evaluation (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Bài LDA và kiểm tra output (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Bài RNN/SMS và supervised learning (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Slide NLP Pipeline (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Slide Evaluation (tài liệu học phần trong workspace gốc, không đóng gói repo).
- Đề cương học phần (tài liệu học phần trong workspace gốc, không đóng gói repo).

## 26. Tiến độ MVP và phần mở rộng

1. Hoàn tất scaffold, types và offset contract.
2. Hoàn tất GPU preflight, audit/mapping, split và smoke training.
3. Hoàn tất training chính thức, chọn checkpoint bằng validation và kiểm tra Unicode.
4. Hoàn tất input → analyze → review → preview → copy/TXT.
5. Hoàn tất benchmark NER-only/regex/hybrid và phân tích lỗi.
6. Hoàn tất Evaluation, states và E2E desktop/mobile.
7. Hoàn tất production CPU, kiểm chứng thiếu Internet, parity/latency, tài liệu và đóng gói.

Mốc luồng email đầy đủ đã được kiểm chứng bằng checkpoint thật. Các mục ở 3.2 là backlog P1 tùy chọn cho phiên bản sau; không còn task bắt buộc chưa hoàn thành trong MVP đã chốt. Đọc `docs/handoff.md` để mở bản demo hoặc tái lập.
