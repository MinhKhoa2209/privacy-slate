# Hỏi đáp bảo vệ

Số liệu lấy từ [báo cáo v5](reports/training_evaluation_v5.md), [báo cáo v3](reports/training_evaluation_v3.md) và [dataset card](reports/dataset_card.md).

## Dữ liệu

**Dataset gốc có bao nhiêu dòng, và dùng bao nhiêu để train?**
200.000 văn bản: 100.000 train và 100.000 test. Model học trên 92.394 văn bản với 217.197 nhãn. Validation có 2.996 văn bản, tập kiểm tra cuối có 3.000.

**Vì sao không dùng đủ 100.000 dòng train?**
494 dòng có nhãn sai vị trí, 1.197 dòng có nhãn không khớp ranh giới token, 2.996 dòng chuyển sang validation, và 2.919 dòng là biến thể còn lại của các văn bản validation. Giữ nhóm cuối trong train sẽ làm điểm validation cao giả tạo.

**Vì sao gộp SSN, mã số thuế và mã định danh quốc gia?**
Vì hình thức trùng nhau. Khi thử một regex SSN trên 20.000 văn bản train, nó khớp cả 200 mã số thuế và 84 mã định danh. Tách ra thì model phải học một ranh giới mà chính dữ liệu cũng không rõ. Về riêng tư, cả ba đều cần che như nhau.

**Dữ liệu tổng hợp thì kết quả có đáng tin không?**
Con số 97,83% đúng cho loại văn bản này. Nhóm chưa đo trên văn bản thật, và nói rõ điều đó trong báo cáo lẫn trên ứng dụng.

## Model

**Có dùng model pretrained không?**
Không. Mạng nơ-ron và vector từ đều train từ đầu trên dữ liệu của dự án. Manifest ghi `external_weights: false`, và ứng dụng từ chối nạp model không có thông tin này.

**Vì sao không dùng BERT hay LLM?**
Đề tài yêu cầu tự train. Ngoài ra, ứng dụng phải chạy trên CPU của máy cá nhân: model nặng 67 MB và xử lý 3.000 ký tự trong khoảng 40 ms (đo trên máy Linux 2 nhân).

**Vì sao không chỉ dùng regex?**
Regex tìm đủ nhưng nhầm nhiều khi các dãy số giống nhau. Regex thẻ tín dụng đạt Recall 99,6% nhưng Precision chỉ 82,3% trên 20.000 văn bản train. Model đạt Precision 99,0% trên tập kiểm tra vì có xét ngữ cảnh. Hai con số này đo trên hai tập khác nhau, nên chỉ cho thấy xu hướng.

**Phần cải thiện lớn nhất đến từ đâu?**
Từ dữ liệu. Tăng từ 6.000 văn bản lên toàn bộ dữ liệu train giúp F1 validation tăng khoảng 3,7 điểm. Vector FastText và lịch learning rate mỗi thứ thêm khoảng 0,2 điểm. Train dài gấp đôi cho chín loại thêm 0,37 điểm.

**Mở rộng từ ba lên chín loại có làm model kém đi không?**
Không đo được sự khác biệt. Trên cùng 3.000 văn bản, F1 của ba loại cũ là 98,20% với model cũ và 98,21% với model mới; khoảng tin cậy 95% của chênh lệch là −0,18 đến +0,20 điểm.

**Vì sao không hiện điểm tin cậy?**
Nhóm đã thử tính xác suất bằng beam search và thấy không đáng tin: một vùng vô lý vẫn được 0,998. API trả `null` thay vì đưa ra con số gây hiểu lầm.

## Đánh giá

**Làm sao biết kết quả không bị "học tủ"?**
Tập kiểm tra được khóa bằng mã băm và commit trước khi train. Nó không chung `uid`, không trùng và không gần trùng với dữ liệu train. Mọi lựa chọn dựa trên validation theo quy tắc viết sẵn trong `configs/v5/selection_rule.json`. Hệ thống được khóa bằng một commit rồi mới chấm, và chỉ chấm một lần.

**Vì sao validation (98,26%) cao hơn kiểm tra (97,83%)?**
Hai tập lấy từ hai tệp khác nhau và có tỉ lệ các loại khác nhau. Ngoài ra, cấu hình được chọn theo validation nên điểm validation thường hơi lạc quan. Tập kiểm tra còn giữ lại 70 nhãn mà tokenizer không biểu diễn được và tính chúng là lỗi.

**Vì sao mã định danh có F1 thấp nhất?**
Loại này gồm nhiều định dạng của nhiều nước. Một phần lỗi đến từ dataset: trên validation, 15 trong 23 trường hợp "nhận nhầm" thật ra là SSN mà dataset không gắn nhãn. Nhóm không sửa đáp án để tăng điểm.

**Thí nghiệm nào thất bại?**
Nhãn phụ cho ngày thường và các loại mã khác. Nhóm kỳ vọng model sẽ phân biệt số tốt hơn, nhưng F1 giảm 0,14 điểm nên bỏ. Ở vòng v3, pretrain và tăng cường dữ liệu cũng không giúp thêm.

**Vì sao chỉ chạy hai seed?**
Do giới hạn giờ GPU: mỗi lần train cuối mất khoảng 97 phút. Hai lần chạy của cấu hình được chọn chỉ lệch 0,03 điểm, nhưng nhóm vẫn coi các chênh lệch nhỏ là tham khảo.

## Ứng dụng

**Vì sao bỏ tiếng Việt?**
Bản trước có phần tiếng Việt dựa trên quy tắc, F1 91,5%, đo trên một tập nhỏ do AI hỗ trợ soạn. Nhóm chưa có dữ liệu tiếng Việt thật để train và đánh giá đúng chuẩn, nên chọn làm tốt một ngôn ngữ với model tự train. Bản song ngữ vẫn được lưu ở tag `v4.2.1-bilingual`.

**Nếu người dùng dán văn bản tiếng Việt thì sao?**
Ứng dụng cảnh báo rằng văn bản không phải tiếng Anh và thông tin ở đó sẽ bị sót. Trên 3.000 văn bản tiếng Anh, cảnh báo này không hiện nhầm lần nào.

**Balanced và Catch more khác nhau thế nào?**
Catch more bật thêm quy tắc. Trên tập kiểm tra, số thông tin chưa che hết giảm từ 154 xuống 120, đổi lại số lần nhận nhầm tăng từ 169 lên 210. F1 gần như bằng nhau.

**Vì sao PDF xuất ra là ảnh?**
Vì vẽ ô đen đè lên chữ không xóa được chữ bên dưới. Vẽ lại trang thành ảnh loại bỏ hoàn toàn lớp chữ, đổi lại PDF không tìm kiếm được.

**Che xong thì văn bản đã an toàn chưa?**
Không thể bảo đảm. Hệ thống có thể bỏ sót, và những chi tiết như chức vụ hay thành phố vẫn có thể gợi ra một người. Vì vậy bước rà soát của người dùng là bắt buộc.
