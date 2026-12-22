# Hỏi đáp bảo vệ — phần v3

Số liệu cụ thể nằm trong [training_evaluation_v3.md](reports/training_evaluation_v3.md) và [model_card.md](reports/model_card.md). Hai file này được sinh tự động từ file kết quả, không chép tay.

**Model v3 có dùng model pretrained bên ngoài không?**
Không. Model train từ đầu trên Nemotron-PII. Nếu có word vectors hay tok2vec pretrain thì cũng do nhóm tự train trên corpus đã pin, và corpus đó đã loại mọi UID của validation và holdout. Manifest ghi `external_weights: false`, và registry từ chối nạp checkpoint thiếu manifest corpus.

**Vì sao tin được cải tiến là thật?**
- Holdout v3 (3.000 document, mỗi UID một document) được khóa bằng manifest và commit trước thí nghiệm đầu tiên.
- Mọi lựa chọn (thành phần, checkpoint, hậu xử lý) chỉ dựa trên validation, theo quy tắc khai báo trước trong `configs/v3/selection_rule.json`.
- Holdout được chấm đúng một lần sau khi đóng băng hệ thống. Script từ chối chấm lại nếu hệ thống đã thay đổi.
- Mọi so sánh trên holdout dùng paired bootstrap trên cùng tập document và báo cáo CI 95%.

**Vì sao giảm từ 3 seed xuống 2 seed?**
Do hạn chót và số giờ GPU có hạn. Thay đổi được ghi thành mục `amendment` trong quy tắc chọn, quyết định trước khi có kết quả nào từ E1 trở đi. Hệ quả: độ lệch chuẩn giữa các seed chỉ mang tính tham khảo. Đây là giới hạn đã được nêu rõ.

**Phần cải thiện lớn nhất đến từ đâu?**
Từ việc dùng toàn bộ dữ liệu train sạch (khoảng 93 nghìn document, cả hai biến thể us/intl của mỗi UID) thay vì 6.000 document. Learning curve E1 cho thấy điều này. Các thành phần khác được giữ hoặc bỏ theo quy tắc; bảng quyết định có trong báo cáo.

**Vì sao gộp số fax vào PHONE?**
Về mặt riêng tư, fax cũng là số liên lạc cần che. Trong tập train, cả 7.357 span fax đều có định dạng giống số điện thoại, và nhãn gốc không phân biệt được fax với phone chỉ bằng hình thức. Quyết định này được đưa ra trước khi tạo holdout v3, và mọi baseline được tính lại theo cùng quy ước.

**Vì sao danh xưng (Dr., Mr.) không thuộc tên?**
Vì quy ước của chính dữ liệu gốc: trong tập train, 73 trên 75 trường hợp để danh xưng nằm ngoài span tên. Ngoài ra, danh xưng không định danh một người cụ thể.

**Vì sao không có điểm tin cậy (confidence) dựa trên beam?**
Nhóm đã kiểm chứng: giải mã beam trên model train greedy cho xác suất sai lệch, ví dụ 0,998 cho một span vô lý. Vì vậy API trả `confidence: null` thay vì đưa ra một con số gây hiểu lầm. Thay vào đó, app có ba mức độ nhạy, mỗi mức đều đo được trên holdout.

**Validation và holdout có so được với nhau không?**
Không trực tiếp. Validation lấy từ official train, còn holdout lấy từ official test, và official test có mật độ PERSON cao hơn (khoảng 0,98 so với khoảng 0,65 mỗi document). So sánh giữa các hệ thống chỉ được làm trên cùng một tập.

**Giới hạn lớn nhất là gì?**
Dữ liệu tiếng Anh là synthetic từ một nguồn; tập tiếng Việt nhỏ và do một tác giả AI viết, nên chưa có số liệu trên văn bản thật. Văn bản trộn Việt–Anh còn bỏ sót nhiều tên (recall 59%). Hệ thống không thay thế việc người dùng rà soát trước khi chia sẻ.

## Bổ sung v4

**Vì sao tiếng Việt dùng quy tắc mà không dùng model?**
Yêu cầu là tự train, nên không dùng được PhoBERT hay trọng số có sẵn. Nhóm đã train một model PERSON tiếng Việt từ đầu trên 21.600 văn bản tổng hợp. Nó đạt 99,95% trên dữ liệu tổng hợp nhưng chỉ 85,7% trên tập dev viết tay, thấp hơn quy tắc (96,6%), nên theo quy tắc khai báo trước, nhóm không dùng nó. Kết quả nằm ở `reports/vi/model_experiment.json`.

**Sao biết quy tắc không "học thuộc" tập kiểm tra?**
Quy tắc được phát triển trên một tập dev riêng 40 văn bản. Tập kiểm tra tiếng Việt và tập trộn được khóa manifest và chỉ chấm sau khi chốt. Sau khi thấy lỗi trên tập trộn, nhóm không sửa quy tắc theo nó; cải tiến tiếp theo cần một tập dev trộn mới. Tuy vậy cùng một tác giả viết quy tắc và dữ liệu, nên kết quả có thể lạc quan.

**Dãy 12 chữ số có bị coi là CCCD không?**
Không, trừ khi có nhãn như "CCCD:", "căn cước", "số định danh" ở gần, và ba số đầu là mã tỉnh hợp lệ. Số tài khoản, mã số thuế, hộ chiếu cũng chỉ được nhận khi có nhãn. Số điện thoại cần đầu số Việt Nam hợp lệ hoặc từ gợi ý như "SĐT", "hotline".

**Tải PDF lên thì file gốc có được làm sạch không?**
Không. Ứng dụng che trên văn bản trích xuất và nói rõ điều đó trên giao diện. Che trực tiếp trong PDF đòi hỏi xóa chữ khỏi content stream (phủ hình chữ nhật không phải là xóa) và là giai đoạn sau.

**Tiếng Anh có bị ảnh hưởng bởi phần tiếng Việt không?**
Trên cùng holdout tiếng Anh, F1 là 98,61% so với 98,64% của v3, trong khoảng tin cậy; trên validation hai phiên bản bằng nhau. CI chặn nếu F1 tiếng Anh giảm quá 0,5 điểm.
