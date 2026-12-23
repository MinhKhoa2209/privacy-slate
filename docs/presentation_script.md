# Kịch bản trình bày Privacy Slate — khoảng 12 phút

Phần trong ngoặc vuông là thao tác, không đọc thành tiếng. Nên tập một lần trên máy trình chiếu và bấm giờ.

| Phần | Nội dung | Thời lượng |
|---|---|---:|
| 1 | Giới thiệu đề tài | 1 phút |
| 2 | Dataset: nguồn tải và các cột quan trọng | 1,5 phút |
| 3 | Tiền xử lý dữ liệu | 2 phút |
| 4 | Kỹ thuật NLP trong model | 1,5 phút |
| 5 | Quy trình train và chọn model | 1,5 phút |
| 6 | Mở rộng sang tiếng Việt | 1 phút |
| 7 | Kết quả đánh giá | 1,5 phút |
| 8 | Demo | 1,5 phút |
| 9 | Giới hạn và kết luận | 0,5 phút |

**Chuẩn bị trước:**
- Nhấp đúp `run_local\start_app.bat`, kiểm tra góc phải trên có dòng "Xử lý trên máy này".
- Mở sẵn trang **Đánh giá** ở một tab khác của trình duyệt.
- Mở sẵn `data\raw\nemotron-pii\csv\train_sample_200.csv` bằng Excel.
- Mở sẵn thư mục `data\samples\docx\` để lấy tệp demo.

---

## 1. Giới thiệu đề tài

Kính chào thầy cô và các bạn. Đề tài của nhóm là **Privacy Slate: phát hiện và che thông tin cá nhân trong văn bản**.

Hãy hình dung một tình huống quen thuộc: ta nhờ một công cụ AI tóm tắt hợp đồng, và dán cả văn bản vào đó. Trong đoạn vừa dán có tên, số điện thoại, số căn cước của người khác, và tất cả đã được gửi tới một máy chủ mà ta không kiểm soát.

Privacy Slate xử lý bước ngay trước đó. Ứng dụng tìm thông tin cá nhân, cho người dùng rà soát, rồi tạo ra bản đã che. Toàn bộ chạy trên máy cá nhân.

Về mặt NLP, đây là bài toán **rút trích thông tin**, cụ thể là nhận dạng thực thể có tên, viết tắt là NER. Đầu vào là một văn bản. Đầu ra là vị trí bắt đầu, vị trí kết thúc và loại của từng thông tin cần che.

*Để máy học được cách tìm những vị trí đó, trước hết cần một bộ dữ liệu đã đánh dấu sẵn chúng nằm ở đâu.*

## 2. Dataset

[Chuyển sang tệp `train_sample_200.csv`.]

Nhóm dùng bộ **Nemotron-PII của NVIDIA**, tải từ Hugging Face tại địa chỉ `huggingface.co/datasets/nvidia/Nemotron-PII`, giấy phép CC BY 4.0. Phiên bản nhóm tải có 200.000 bản ghi tiếng Anh, chia đều thành 100.000 train và 100.000 test.

Đây là dữ liệu tổng hợp, tức là do máy sinh ra. Với đề tài về quyền riêng tư, đó là một lợi thế: có nhiều ví dụ để học mà không dùng thông tin của người thật.

Mỗi bản ghi có chín cột, trong đó ba cột quyết định việc train:

- **`text`** là nội dung văn bản, tức đầu vào của model.
- **`spans`** là nhãn, tức đáp án. Mỗi nhãn gồm vị trí đầu, vị trí cuối và loại thông tin.
- **`uid`** là mã định danh, dùng để chia dữ liệu cho đúng.

[Chỉ vào dòng dữ liệu đầu tiên.]

Ví dụ ở dòng đầu tiên, văn bản là "I, Jason, am applying…", và cột `spans` cho biết từ ký tự 3 đến ký tự 8 là "Jason", loại `first_name`.

Các cột còn lại như lĩnh vực, loại tài liệu, định dạng chỉ giúp mô tả dữ liệu. Riêng cột `text_tagged` chứa sẵn đáp án ngay trong văn bản, nên nhóm không đưa vào model để tránh lộ nhãn.

*Tuy nhiên, dữ liệu tải về chưa dùng được ngay: có nhãn sai vị trí, có văn bản gần giống nhau, và tên người lại bị tách thành hai loại nhãn. Vì vậy bước tiếp theo là tiền xử lý.*

## 3. Tiền xử lý dữ liệu

Quy trình gồm năm bước, và thứ tự là có chủ đích.

**Bước một, khóa tập kiểm tra cuối.** Trước khi train bất cứ thứ gì, nhóm lấy 3.000 văn bản từ phần test gốc làm tập holdout. Nhóm loại những văn bản trùng hoặc gần trùng với dữ liệu train, rồi khóa tập này bằng mã băm. Làm việc này đầu tiên để về sau không thể vô tình chỉnh model theo đề thi.

**Bước hai, chuẩn hóa nhãn.** `first_name` và `last_name` đứng liền nhau được ghép thành một nhãn PERSON. Số điện thoại và số fax cùng thành PHONE. Model tiếng Anh vì thế học ba nhãn: PERSON, EMAIL và PHONE.

**Bước ba, làm sạch.** Bản ghi có nhãn chính sai vị trí bị loại. Email không có ký tự @ và số điện thoại dưới 7 chữ số bị bỏ nhãn. Danh xưng như "Dr." được tách khỏi tên.

**Bước bốn, tách từ và căn nhãn.** Văn bản được tách thành token, rồi kiểm tra từng nhãn có khớp ranh giới token hay không. Nhãn chính bị lệch thì loại cả bản ghi, vì model sẽ học sai.

**Bước năm, chia train và validation.** Mỗi `uid` có hai biến thể gần giống nhau, kiểu Mỹ và kiểu quốc tế. Nếu một biến thể nằm ở train, biến thể kia nằm ở validation, điểm số sẽ cao giả tạo. Vì vậy nhóm chia theo `uid`, để hai tập không có `uid` chung.

Kết quả, từ 100.000 bản ghi gốc còn **93.248 văn bản train** và **3.000 văn bản validation**.

Có một điểm khác với bài toán phân loại văn bản: nhóm **không** chuyển chữ thường, không bỏ stop word, không stemming trên văn bản gốc. Lý do là ứng dụng phải che đúng từng ký tự; chỉ cần văn bản bị sửa đi một chút, mọi vị trí phía sau sẽ lệch.

*Dữ liệu đã sạch, nhưng vẫn là chữ, còn mạng nơ-ron chỉ làm việc với số. Phần tiếp theo là cách biến chữ thành số và cách model đọc chúng.*

## 4. Kỹ thuật NLP trong model

[Chiếu sơ đồ kiến trúc trong README.]

Model đi qua ba tầng, tương ứng với ba câu hỏi.

**Tầng một: từ này là từ gì?** Đây là bước biểu diễn văn bản. Mỗi từ được mô tả bằng hai nguồn thông tin:

- Vector FastText do nhóm tự train theo kiểu CBOW, tức là đoán từ ở giữa dựa vào các từ xung quanh. Cửa sổ tối đa 5 từ mỗi bên, vector 128 chiều. Nhờ đó các từ xuất hiện trong ngữ cảnh giống nhau có vector gần nhau.
- Đặc trưng hình thức gồm dạng chuẩn hóa, tiền tố, hậu tố và hình dạng chữ. Ví dụ "Jason" có hình dạng một chữ hoa theo sau là các chữ thường. Gặp một tên chưa từng thấy, model vẫn có manh mối để đoán.

**Tầng hai: xung quanh nó có gì?** Từ "May" có thể là tên người, cũng có thể là tháng Năm, và chỉ ngữ cảnh mới phân biệt được. Nhóm dùng mạng tích chập CNN bốn lớp trượt trên chuỗi từ. Mỗi lớp nhìn thêm một từ ở mỗi bên, nên qua bốn lớp, mỗi từ nắm được khoảng bốn từ trước và bốn từ sau.

**Tầng ba: nó có thuộc một thực thể không?** Bộ giải mã đọc từ trái sang phải. Tại mỗi từ, nó quyết định bắt đầu, nối tiếp, kết thúc một thực thể, hoặc bỏ qua. Cách này gọi là transition-based, và cho ra trọn cụm "Sarah Johnson" thay vì hai từ rời.

*Kiến trúc đã có, nhưng ban đầu các trọng số chỉ là số ngẫu nhiên. Vậy model học như thế nào, và làm sao biết cấu hình nào là tốt?*

## 5. Quy trình train và chọn model

Nhóm dùng thư viện spaCy, train từ đầu trên GPU và không dùng trọng số có sẵn. Mỗi vòng lặp, model đoán nhãn cho một lô văn bản, so với đáp án để tính sai số, rồi thuật toán Adam cập nhật trọng số. Quá trình kéo dài tối đa 10.000 bước, dropout 0,2 để hạn chế học thuộc. Cứ 1.000 bước, model được chấm trên validation và nhóm giữ lại bản tốt nhất.

Thay vì đoán cấu hình, nhóm chạy thí nghiệm lần lượt, mỗi lần thêm một thành phần. Quy tắc được đặt ra từ trước: thành phần chỉ được giữ nếu F1 trên validation tăng ít nhất 0,1 điểm và Recall không giảm quá 0,1 điểm.

| Thí nghiệm | F1 validation | Quyết định |
|---|---:|---|
| 6.000 văn bản | 94,44% | mốc so sánh |
| Toàn bộ 93.248 văn bản | 98,13% | giữ |
| Thêm nhãn phụ (địa điểm, tổ chức) | 98,03% | bỏ |
| Thêm vector FastText | 98,35% | giữ |
| Thêm pretrain | 98,17% | bỏ |
| Thêm lịch learning rate tăng rồi giảm dần | **98,56%** | giữ, model cuối |
| Thêm tăng cường dữ liệu | 98,56% | bỏ, không cải thiện F1 |

Bảng này cho thấy hai điều. Thứ nhất, **dữ liệu đóng góp nhiều nhất**: dùng toàn bộ dữ liệu giúp tăng gần 3,7 điểm, trong khi mỗi kỹ thuật bổ sung chỉ tăng khoảng 0,2 điểm. Thứ hai, thêm kỹ thuật không phải lúc nào cũng tốt hơn, nên ba thành phần đã bị loại.

*Đến đây đã có một model tiếng Anh tốt. Nhưng người dùng của ứng dụng là người Việt, và khi thử với tên người Việt, model này gần như không nhận ra.*

## 6. Mở rộng sang tiếng Việt

Nguyên nhân là model chỉ học từ văn bản tiếng Anh, và nhóm chưa có bộ dữ liệu tiếng Việt phù hợp. Vì vậy với tiếng Việt, nhóm dùng **quy tắc ngôn ngữ và biểu thức chính quy**. Khi người dùng đưa văn bản vào, ứng dụng xử lý theo bốn bước:

1. **Chuẩn hóa Unicode.** Chữ "ệ" có thể được lưu bằng nhiều cách khác nhau. Đưa về một dạng thống nhất thì quy tắc mới khớp được.
2. **Nhận diện ngôn ngữ từng đoạn:** tiếng Việt, tiếng Anh, hay trộn cả hai.
3. **Tìm thông tin.** Model NER lo phần tiếng Anh. Quy tắc lo phần tiếng Việt: họ phổ biến, danh xưng, đầu số điện thoại, nhãn như "CCCD:", "Địa chỉ:".
4. **Gộp kết quả** và xử lý những vùng chồng lên nhau.

Nhờ các quy tắc này, số loại thông tin tăng từ ba lên tám, thêm địa chỉ, căn cước, mã số thuế, hộ chiếu và số tài khoản.

Nhóm cũng đã thử train model tiếng Việt ba lần, chủ yếu bằng dữ liệu tổng hợp. Lần đầu, model đạt gần 100% trên dữ liệu tổng hợp. Nhưng khi ghép vào hệ thống và thử trên văn bản viết tay, F1 tên người lại giảm từ khoảng 97% xuống 86%. Hai lần sau cũng không giúp kết quả tốt hơn, nên nhóm chỉ giữ quy tắc.

*Như vậy hệ thống có hai phần hoạt động theo hai cách khác nhau, nên cũng cần được đánh giá riêng.*

## 7. Kết quả đánh giá

[Chuyển sang tab trình duyệt có trang Đánh giá, thẻ "Hiện tại".]

Nhóm dùng ba chỉ số:

- **Precision:** trong những gì hệ thống đã che, bao nhiêu phần là đúng.
- **Recall:** trong những gì cần che, hệ thống tìm được bao nhiêu.
- **F1:** trung bình điều hòa của hai chỉ số trên.

Một thực thể chỉ được tính đúng khi khớp cả vị trí đầu, vị trí cuối và loại. Với bài toán này, Recall thấp đáng lo hơn, vì bỏ sót nghĩa là lộ thông tin.

| Tập kiểm tra | Văn bản | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Tiếng Anh | 3.000 | 98,8% | 98,5% | **98,6%** |
| Tiếng Việt | 248 | 93,7% | 89,3% | **91,5%** |
| Trộn Việt – Anh | 191 | 95,3% | 77,7% | **85,6%** |

**Tiếng Anh** đạt 98,6%, tăng 6,8 điểm so với phiên bản trước trên cùng tập kiểm tra. Email và số điện thoại đều trên 99% vì có hình thức rõ ràng. Tên người thấp hơn một chút, 97,9%, vì phụ thuộc nhiều vào ngữ cảnh.

**Tiếng Việt** đạt 91,5%. Phiên bản trước chỉ đạt 79,3% trên cùng tập này. Phần yếu nhất là địa chỉ, với F1 khoảng 70%, vì cách viết rất đa dạng và nhiều địa chỉ không có số nhà.

**Văn bản trộn** là khó nhất, đạt 85,6%. Precision vẫn cao nhưng Recall chỉ gần 78%: những gì hệ thống che thì hầu hết là đúng, nhưng nó còn bỏ sót, chủ yếu là tên một âm tiết trong tin nhắn.

Các tập tiếng Việt và tập trộn được soạn với sự hỗ trợ của AI, dùng thông tin giả, và được khóa trước khi chỉnh quy tắc. Bảng trên là kết quả của lần chấm đầu tiên.

*Từ những con số này, ta cùng xem hệ thống hoạt động thế nào trên văn bản cụ thể.*

## 8. Demo

[Mở trang Rà soát. Ở mục "Thử nhanh với", chọn "Biểu mẫu tiếng Việt", rồi bấm "Tìm thông tin nhạy cảm".]

Đây là một biểu mẫu tiếng Việt. Ứng dụng tìm được tên, căn cước, số điện thoại, email, số tài khoản và địa chỉ.

[Chỉ vào dòng "mã đơn hàng 0981234567".]

Dãy số này giống hệt một số điện thoại, nhưng đứng sau chữ "mã đơn hàng" nên không bị che. Đây là lúc ngữ cảnh phát huy tác dụng.

[Bỏ chọn một vùng, rồi mở "Bản đã che".]

Người dùng có quyền quyết định cuối cùng: giữ lại vùng nào, che vùng nào. Cùng một người luôn được thay bằng cùng một nhãn, nên văn bản sau khi che vẫn đọc hiểu được.

[Chọn "Thay tài liệu", tải tệp `01_hop_dong_lao_dong.docx`, bấm "Tìm thông tin nhạy cảm", rồi "Xuất bản đã che" và tải về định dạng DOCX.]

Với tệp Word, ứng dụng xuất lại tệp đã che và giữ nguyên định dạng, kể cả trong bảng, đầu trang và chân trang.

*Demo cho thấy hệ thống dùng được, nhưng cũng cần nói rõ những gì nó chưa làm được.*

## 9. Giới hạn và kết luận

Hệ thống có ba giới hạn chính. Dữ liệu tiếng Anh là dữ liệu tổng hợp từ một nguồn. Các tập kiểm tra tiếng Việt chưa phải văn bản thật, và do cùng một nguồn soạn ra với các quy tắc, nên kết quả có thể lạc quan. Tên trong tin nhắn trộn và địa chỉ thiếu số nhà vẫn hay bị sót, vì vậy người dùng vẫn cần đọc lại trước khi chia sẻ.

Hướng phát triển đầu tiên là thu thập và gán nhãn văn bản tiếng Việt thật, vừa để đánh giá khách quan hơn, vừa để train một model tiếng Việt.

Tóm lại, nhóm đã đi trọn một quy trình NLP: từ dữ liệu, tiền xử lý, biểu diễn văn bản, train model, đánh giá, cho đến một ứng dụng chạy được trên máy cá nhân. Cảm ơn thầy cô và các bạn đã lắng nghe. Nhóm xin nhận câu hỏi.

---

## Ghi chú cho người trình bày (không đọc)

- **Số trên trang Đánh giá có thể khác bảng ở phần 7.** Trang hiện tiếng Việt 92,1% vì đã chấm lại sau vài sửa lỗi nhỏ (v4.2.1). Bảng dùng 91,5% là lần chấm đầu tiên, khi lỗi của tập kiểm tra chưa ai xem. Nếu được hỏi, hãy giải thích đúng như vậy.
- **README của NVIDIA ghi tổng 100.000 bản ghi**, nhưng hai tệp của phiên bản nhóm tải thực tế có 100.000 train và 100.000 test.
- **Model không trả điểm tin cậy.** Ba mức độ nhạy khác nhau ở bộ quy tắc được bật, không phải ở ngưỡng xác suất.
- **Số ở bảng thí nghiệm** là trung bình hai lần chạy (seed 42 và 43); riêng dòng 6.000 văn bản chỉ chạy một lần.
- **Nếu chỉ có 8 phút:** bỏ phần tải tệp Word ở phần 8, đọc gọn phần 5 bằng hai kết luận cuối bảng, và gộp phần 6 còn bốn bước xử lý.

| Nếu bị hỏi về | Nguồn số liệu |
|---|---|
| Dataset, tiền xử lý | `docs/reports/dataset_card.md`, `artifacts/v3/split_manifest.json` |
| Thí nghiệm, kết quả tiếng Anh | `docs/reports/training_evaluation_v3.md` |
| Kết quả tiếng Việt và văn bản trộn | `reports/vi/v4_2_test_v3.json` |
| Ba lần thử model tiếng Việt | `reports/vi/model_experiment.json`, `reports/vi/cv_experiment.json` |
