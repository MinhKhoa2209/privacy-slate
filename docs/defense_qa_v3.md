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
Dữ liệu synthetic từ một nguồn, chỉ tiếng Anh, chỉ ba nhãn được phục vụ. Hệ thống không thay thế việc người dùng rà soát trước khi chia sẻ văn bản.
