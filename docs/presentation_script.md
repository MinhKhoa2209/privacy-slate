# Kịch bản trình bày Privacy Slate: khoảng 12 phút

Phần trong ngoặc vuông là thao tác, không đọc thành tiếng. Nên tập một lần trên máy trình chiếu và bấm giờ.

| Phần | Nội dung | Thời lượng |
|---|---|---:|
| 1 | Giới thiệu đề tài | 1 phút |
| 2 | Dataset: nguồn tải và các cột quan trọng | 1,5 phút |
| 3 | Tiền xử lý dữ liệu | 2 phút |
| 4 | Kỹ thuật NLP trong model | 1,5 phút |
| 5 | Quy trình train và chọn model | 1,5 phút |
| 6 | Từ model đến ứng dụng | 1 phút |
| 7 | Kết quả đánh giá | 1,5 phút |
| 8 | Demo | 1,5 phút |
| 9 | Giới hạn và kết luận | 0,5 phút |

**Chuẩn bị trước:**
- Nhấp đúp `run_local\start_app.bat`, kiểm tra góc phải trên có dòng "Runs on this computer".
- Mở sẵn trang **Evaluation** ở một tab khác của trình duyệt.
- Mở sẵn `data\raw\nemotron-pii\csv\train_sample_200.csv` bằng Excel.
- Mở sẵn thư mục `data\samples\docx\` để lấy tệp demo.

---

## 1. Giới thiệu đề tài

Kính chào thầy cô và các bạn. Đề tài của nhóm là **Privacy Slate: phát hiện và che thông tin cá nhân trong văn bản tiếng Anh**.

Hãy hình dung một tình huống quen thuộc: ta nhờ một công cụ AI tóm tắt email của khách hàng, và dán cả nội dung vào đó. Trong đoạn vừa dán có tên, số thẻ tín dụng, số tài khoản của người khác, và tất cả đã được gửi tới một máy chủ mà ta không kiểm soát.

Privacy Slate xử lý bước ngay trước đó. Ứng dụng tìm thông tin cá nhân, cho người dùng rà soát, rồi tạo ra bản đã che. Toàn bộ chạy trên máy cá nhân.

Về mặt NLP, đây là bài toán **rút trích thông tin**, cụ thể là nhận dạng thực thể có tên, viết tắt là NER. Đầu vào là một văn bản. Đầu ra là vị trí bắt đầu, vị trí kết thúc và loại của từng thông tin cần che.

*Để máy học được cách tìm những vị trí đó, trước hết cần một bộ dữ liệu đã đánh dấu sẵn chúng nằm ở đâu.*

## 2. Dataset

[Chuyển sang tệp `train_sample_200.csv`.]

Nhóm dùng bộ **Nemotron-PII của NVIDIA**, tải từ Hugging Face tại địa chỉ `huggingface.co/datasets/nvidia/Nemotron-PII`, giấy phép CC BY 4.0. Phiên bản nhóm tải có 200.000 văn bản tiếng Anh, chia đều thành 100.000 train và 100.000 test.

Đây là dữ liệu tổng hợp, tức là do máy sinh ra. Với đề tài về quyền riêng tư, đó là một lợi thế: có nhiều ví dụ để học mà không dùng thông tin của người thật.

Mỗi dòng có chín cột, trong đó ba cột quyết định việc train:

- **`text`** là nội dung văn bản, tức đầu vào của model.
- **`spans`** là nhãn, tức đáp án. Mỗi nhãn gồm vị trí đầu, vị trí cuối và loại thông tin.
- **`uid`** là mã định danh, dùng để chia dữ liệu cho đúng.

[Chỉ vào dòng dữ liệu đầu tiên.]

Ví dụ ở dòng đầu tiên, văn bản là "I, Jason, am applying…", và cột `spans` cho biết từ ký tự 3 đến ký tự 8 là "Jason", loại `first_name`.

Các cột còn lại như lĩnh vực, loại tài liệu, định dạng chỉ giúp mô tả dữ liệu. Riêng cột `text_tagged` chứa sẵn đáp án ngay trong văn bản, nên nhóm không đưa vào model để tránh lộ nhãn.

*Tuy nhiên, dữ liệu tải về chưa dùng được ngay: có nhãn sai vị trí, có văn bản gần giống nhau, và cùng một loại thông tin lại bị chia thành nhiều nhãn nhỏ. Vì vậy bước tiếp theo là tiền xử lý.*

## 3. Tiền xử lý dữ liệu

Quy trình gồm năm bước, và thứ tự là có chủ đích.

**Bước một, khóa tập kiểm tra cuối.** Trước khi train, nhóm lấy 3.000 văn bản từ phần test gốc làm tập kiểm tra. Nhóm loại những văn bản trùng hoặc gần trùng với dữ liệu train, rồi khóa tập này bằng mã băm. Làm việc này đầu tiên để về sau không thể vô tình chỉnh model theo đề thi.

**Bước hai, gộp nhãn.** Dataset có 55 loại nhãn nhỏ. Nhóm chọn những loại cần che nhất và gộp 16 nhãn gốc thành **chín loại**: tên người, email, số điện thoại, địa chỉ, ngày sinh, mã định danh, thẻ tín dụng, tài khoản ngân hàng và địa chỉ IP. Ví dụ, họ và tên đứng liền nhau được ghép thành một; số an sinh xã hội và mã số thuế được gộp chung, vì chúng viết giống hệt nhau.

**Bước ba, làm sạch.** Văn bản có nhãn sai vị trí bị loại. Email không có ký tự @ và số điện thoại dưới 7 chữ số bị bỏ nhãn. Danh xưng như "Dr." được tách khỏi tên.

**Bước bốn, tách từ và căn nhãn.** Văn bản được tách thành token, rồi kiểm tra từng nhãn có khớp ranh giới token hay không. Nhãn bị lệch thì loại cả văn bản, vì model sẽ học sai.

**Bước năm, chia train và validation.** Mỗi `uid` có hai biến thể gần giống nhau, kiểu Mỹ và kiểu quốc tế. Nếu một biến thể nằm ở train, biến thể kia nằm ở validation, điểm số sẽ cao giả tạo. Vì vậy nhóm chia theo `uid`, để hai tập không có `uid` chung.

Kết quả, từ 100.000 văn bản gốc còn **92.394 văn bản train** với hơn 217.000 nhãn, và **2.996 văn bản validation**.

Có một điểm khác với bài toán phân loại văn bản: nhóm **không** chuyển chữ thường, không bỏ stop word, không stemming. Lý do là ứng dụng phải che đúng từng ký tự; chỉ cần văn bản bị sửa đi một chút, mọi vị trí phía sau sẽ lệch.

*Dữ liệu đã sạch, nhưng vẫn là chữ, còn mạng nơ-ron chỉ làm việc với số. Phần tiếp theo là cách biến chữ thành số và cách model đọc chúng.*

## 4. Kỹ thuật NLP trong model

[Chiếu sơ đồ trong README.]

Model đi qua ba tầng, tương ứng với ba câu hỏi.

**Tầng một: từ này là từ gì?** Đây là bước biểu diễn văn bản. Mỗi từ được mô tả bằng hai nguồn thông tin:

- Vector FastText do nhóm tự train theo kiểu CBOW, tức là đoán từ ở giữa dựa vào các từ xung quanh. Cửa sổ tối đa 5 từ mỗi bên, vector 128 chiều. Nhờ đó các từ xuất hiện trong ngữ cảnh giống nhau có vector gần nhau.
- Đặc trưng hình thức gồm dạng chuẩn hóa, tiền tố, hậu tố và hình dạng chữ. Ví dụ "Jason" có hình dạng một chữ hoa theo sau là các chữ thường. Gặp một tên chưa từng thấy, model vẫn có manh mối để đoán.

**Tầng hai: xung quanh nó có gì?** Từ "May" có thể là tên người, cũng có thể là tháng Năm. Một dãy chín chữ số có thể là số tài khoản, cũng có thể là mã đơn hàng. Chỉ ngữ cảnh mới phân biệt được. Nhóm dùng mạng tích chập CNN bốn lớp trượt trên chuỗi từ. Mỗi lớp nhìn thêm một từ ở mỗi bên, nên qua bốn lớp, mỗi từ nắm được khoảng bốn từ trước và bốn từ sau.

**Tầng ba: nó có thuộc một thực thể không?** Bộ giải mã đọc từ trái sang phải. Tại mỗi từ, nó quyết định bắt đầu, nối tiếp, kết thúc một thực thể, hoặc bỏ qua. Cách này gọi là transition-based, và cho ra trọn cụm "Sarah Johnson" thay vì hai từ rời.

*Kiến trúc đã có, nhưng ban đầu các trọng số chỉ là số ngẫu nhiên. Vậy model học như thế nào, và làm sao biết cấu hình nào là tốt?*

## 5. Quy trình train và chọn model

Nhóm dùng thư viện spaCy, train từ đầu trên GPU và không dùng trọng số có sẵn. Mỗi vòng lặp, model đoán nhãn cho một lô văn bản, so với đáp án để tính sai số, rồi thuật toán Adam cập nhật trọng số. Cứ 1.000 bước, model được chấm trên validation và nhóm giữ lại bản tốt nhất.

Thay vì đoán cấu hình, nhóm chạy thí nghiệm, mỗi lần đổi một thứ. Quy tắc được đặt ra từ trước: thay đổi chỉ được giữ nếu F1 trên validation tăng ít nhất 0,1 điểm.

**Vòng một, với ba loại thông tin cơ bản, để tìm công thức:**

| Thí nghiệm | F1 validation | Quyết định |
|---|---:|---|
| 6.000 văn bản | 94,44% | mốc so sánh |
| Toàn bộ dữ liệu train | 98,13% | giữ |
| Thêm vector FastText | 98,35% | giữ |
| Thêm lịch learning rate tăng rồi giảm dần | 98,56% | giữ |
| Nhãn phụ, pretrain, tăng cường dữ liệu | không tăng | bỏ |

**Vòng hai, áp dụng công thức đó cho cả chín loại:**

| Thí nghiệm | F1 validation | Quyết định |
|---|---:|---|
| Chín loại, 10.000 bước | 97,89% | mốc so sánh |
| Thêm nhãn phụ để phân biệt các dãy số | 97,75% | bỏ |
| Train 20.000 bước | **98,26%** | giữ, model cuối |

Hai bảng này cho thấy hai điều. Thứ nhất, **dữ liệu đóng góp nhiều nhất**: dùng toàn bộ dữ liệu giúp tăng gần 3,7 điểm, trong khi mỗi kỹ thuật bổ sung chỉ tăng vài phần mười điểm. Thứ hai, ý tưởng nghe hợp lý chưa chắc đã đúng: nhãn phụ được kỳ vọng giúp model bớt nhầm số, nhưng kết quả lại giảm, nên bị loại.

*Model đã được chọn. Nhưng để thành một ứng dụng, xung quanh nó còn cần thêm vài bước.*

## 6. Từ model đến ứng dụng

Khi người dùng đưa văn bản vào, hệ thống xử lý theo bốn bước:

1. **Đọc và chuẩn hóa.** Ứng dụng nhận văn bản dán, tệp TXT, Word và PDF; PDF scan được đọc bằng OCR. Chữ có dấu như "José" có thể được lưu bằng nhiều cách, nên được đưa về một dạng thống nhất. Vị trí trong bản gốc vẫn được giữ lại.
2. **Model tìm thực thể.**
3. **Quy tắc bổ sung.** Ví dụ, ngày đứng ngay sau "born on" mà model bỏ sót thì được thêm vào. Chế độ "Catch more" bật thêm vài quy tắc nữa để bớt sót.
4. **Kiểm tra ngôn ngữ.** Model chỉ đọc được tiếng Anh. Nếu văn bản có đoạn bằng ngôn ngữ khác, ứng dụng cảnh báo thay vì im lặng, vì "không tìm thấy gì" rất dễ bị hiểu là an toàn.

*Hệ thống đã hoàn chỉnh. Câu hỏi còn lại là nó chính xác đến đâu.*

## 7. Kết quả đánh giá

[Chuyển sang tab trình duyệt có trang Evaluation.]

Nhóm dùng ba chỉ số:

- **Precision:** trong những gì hệ thống đã che, bao nhiêu phần là đúng.
- **Recall:** trong những gì cần che, hệ thống tìm được bao nhiêu.
- **F1:** trung bình điều hòa của hai chỉ số trên.

Một thực thể chỉ được tính đúng khi khớp cả vị trí đầu, vị trí cuối và loại. Với bài toán này, Recall thấp đáng lo hơn, vì bỏ sót nghĩa là lộ thông tin.

Trên 3.000 văn bản đã khóa từ đầu, chấm đúng một lần sau khi chốt hệ thống, kết quả là **F1 97,83%**, Precision 98,0% và Recall 97,7%.

| Loại | F1 | Loại | F1 |
|---|---:|---|---:|
| Email | 99,4% | Tài khoản ngân hàng | 97,0% |
| Số điện thoại | 98,9% | Địa chỉ | 96,6% |
| Thẻ tín dụng | 98,9% | Địa chỉ IP | 95,8% |
| Ngày sinh | 98,7% | Mã định danh | 94,6% |
| Tên người | 97,3% | | |

Email và thẻ tín dụng cao nhất vì có hình thức rõ ràng. Mã định danh thấp nhất. Khi xem lại lỗi trên validation, nhóm thấy 15 trong 23 trường hợp bị tính là "nhận nhầm" thật ra là số an sinh xã hội đúng nghĩa mà dataset quên gắn nhãn.

Điều nhóm quan tâm nhất là mở rộng từ ba lên chín loại có làm model kém đi không. So model cũ và model mới trên cùng 3.000 văn bản này, F1 của tên, email và số điện thoại gần như bằng nhau: 98,20% và 98,21%. Nghĩa là thêm sáu loại mới mà không phải đánh đổi.

*Từ những con số này, ta cùng xem hệ thống hoạt động thế nào trên văn bản cụ thể.*

## 8. Demo

[Mở trang Review. Ở mục "Try an example", chọn "Support e-mail", rồi bấm "Search text".]

Đây là email của một khách hàng bị trừ tiền hai lần. Ứng dụng tìm được tên, số thẻ, số tài khoản, số điện thoại và email.

[Chỉ vào "order 8841-22" và "14 October 2026".]

Mã đơn hàng và ngày giao dịch cũng là số, nhưng không bị che, vì ngữ cảnh cho thấy đó không phải thông tin cá nhân.

[Bỏ chọn một mục, rồi mở tab "Masked".]

Người dùng có quyền quyết định cuối cùng: giữ mục nào, che mục nào. Tên Thomas Reed xuất hiện hai lần và được thay bằng cùng một nhãn, nên văn bản sau khi che vẫn đọc hiểu được.

[Mở menu "...", chọn "Replace document", tải tệp `01_employment_contract.docx`, bấm "Search text", rồi "Preview and export", chọn DOCX và tải về.]

Với tệp Word, ứng dụng xuất lại tệp đã che và giữ định dạng, kể cả trong bảng, đầu trang và chân trang.

*Demo cho thấy hệ thống dùng được, nhưng cũng cần nói rõ những gì nó chưa làm được.*

## 9. Giới hạn và kết luận

Hệ thống có ba giới hạn chính. Thứ nhất, dữ liệu là dữ liệu tổng hợp từ một nguồn, nên văn bản thật có thể khó hơn. Thứ hai, ứng dụng chỉ đọc tiếng Anh, và hay sót tên thuộc những nền văn hóa ít xuất hiện trong dữ liệu, trong đó có một số tên Việt. Thứ ba, không model nào tìm được 100%, nên người dùng vẫn cần đọc lại trước khi chia sẻ.

Hướng phát triển là đánh giá trên văn bản thật, và bổ sung dữ liệu tên đa dạng hơn.

Tóm lại, nhóm đã đi trọn một quy trình NLP: từ dữ liệu, tiền xử lý, biểu diễn văn bản, train model, đánh giá, cho đến một ứng dụng chạy được trên máy cá nhân. Cảm ơn thầy cô và các bạn đã lắng nghe. Nhóm xin nhận câu hỏi.

---

## Ghi chú cho người trình bày (không đọc)

- **README của NVIDIA ghi tổng 100.000 bản ghi**, nhưng hai tệp của phiên bản nhóm tải thực tế có 100.000 train và 100.000 test.
- **Model không trả điểm tin cậy.** Hai chế độ Balanced và Catch more khác nhau ở bộ quy tắc được bật, không phải ở ngưỡng xác suất.
- **Số ở các bảng thí nghiệm** là trung bình hai lần chạy (seed 42 và 43); riêng dòng 6.000 văn bản chỉ chạy một lần. Vòng một chỉ tính ba loại, vòng hai tính chín loại, nên **không so trực tiếp hai bảng với nhau**.
- **Validation 98,26% và kiểm tra 97,83% là hai tập khác nhau.** Số chính thức là 97,83%.
- **Nếu chỉ có 8 phút:** bỏ phần tải tệp Word ở phần 8, chỉ nói bảng thứ hai ở phần 5, và đọc gọn phần 6 bằng bước 2 và bước 4.

| Nếu bị hỏi về | Nguồn số liệu |
|---|---|
| Dataset, tiền xử lý | `docs/reports/dataset_card.md`, `artifacts/v5/split_manifest.json` |
| Thí nghiệm vòng một | `docs/reports/training_evaluation_v3.md` |
| Thí nghiệm vòng hai, kết quả | `docs/reports/training_evaluation_v5.md` |
| So sánh model cũ và mới | `reports/v5/comparison_v3.json` |
| Câu hỏi thường gặp | `docs/defense_qa.md` |
