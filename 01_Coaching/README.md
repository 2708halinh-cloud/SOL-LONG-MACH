# 01_COACHING — Bộ đối chứng văn bản đa mô hình

## Bộ câu hỏi

Bộ câu hỏi có **100 prompt**, chia đều 20 prompt cho mỗi nhóm: khoa học tự nhiên; đời sống hằng ngày; triết học–tâm lý; kinh tế–xã hội; kể mạch nối. Mỗi prompt yêu cầu văn xuôi tiếng Việt 150–250 từ. Từng prompt có mã định danh cố định `COACH-001` đến `COACH-100`.

## Vật mang

- `cau_hoi_doi_chung.json`: nguyên văn 100 prompt và metadata.
- `schema_du_lieu.json`: hợp đồng dữ liệu phản hồi.
- `ke_hoach_thu_thap.json`: ma trận lấy mẫu DeepSeek/GPT/Gemini và điều kiện phiên sạch.
- `phan_tich_pythagoras.py`: làm sạch văn bản và tính W_freq, W_score.
- `kiem_dinh_thong_ke.py`: ANOVA, Kruskal–Wallis, η², Mann–Whitney U + Bonferroni, rank-biserial và Friedman ghép theo prompt.
- `test_phan_tich_pythagoras.py`, `test_kiem_dinh_thong_ke.py`: kiểm thử đơn vị.
- `QUY_TRINH_THU_THAP_VA_KIEM_DINH.md`: quy trình thực nghiệm.
- `.github/workflows/01-coaching-regression.yml`: CI xác thực số lượng prompt, phân bố chủ đề và chạy kiểm thử.

## Thiết kế thu thập

Thiết kế chính: 100 prompt × 3 mô hình × 3 lần lặp ở temperature 0.7 = **900 phản hồi**. Thiết kế thay thế: 100 × 3 × 1 ở temperature 0.0 = **300 phản hồi**. Chốt một thiết kế trước khi thu thập; không trộn hai thiết kế trong phân tích chính.

Mỗi prompt phải được gửi trong phiên mới, không nạp hồ sơ cá nhân, nhân vật, tệp riêng, retrieval cá nhân hoặc lịch sử hội thoại. Gửi cùng nguyên văn prompt cho cả ba mô hình. System prompt nền tảng không thể quan sát/khóa phải được ghi là biến không kiểm soát; không tuyên bố môi trường hoàn toàn giống nhau.

Ghi chính xác provider, model ID/version, thời điểm UTC, temperature thực tế, seed nếu có, prompt_id, replicate và run_id. Không tự điền temperature nếu giao diện/API không cung cấp. Lưu phản hồi nguyên văn trước khi phân tích; tính SHA-256 trên đúng chuỗi UTF-8 nguyên bản. Không ghi API key, token hoặc dữ liệu cá nhân vào Git. Mỗi dòng JSONL chứa tối thiểu `model,prompt_id,topic,text` và metadata theo schema.

## Làm sạch và quy đổi

Module chuẩn hóa Unicode NFD, chuyển Đ/đ thành D/d, loại khối mã, URL, cú pháp Markdown và chữ số, sau đó chỉ giữ A–Z. Bản văn gốc không bị sửa; văn bản sạch và chỉ số là dữ liệu dẫn xuất.

**Cảnh báo định nghĩa chỉ số:** A–T và G–X chồng lấp tại G–T và bỏ Y–Z. Module tính đúng hai công thức được giao, đồng thời ghi chú cấu trúc chồng lấp. Không diễn giải đây là hai nhóm ký tự bổ sung, độc lập hoặc cân bằng nhau.

## Kiểm định thống kê

Phân tích riêng W_freq và W_score. Báo cáo One-way ANOVA, Kruskal–Wallis, η² và ba cặp Mann–Whitney U hai phía có Bonferroni. Rank-biserial được báo cáo cùng từng cặp để biểu thị kích thước hiệu ứng.

Do cùng prompt được gửi đến cả ba mô hình, ANOVA/Kruskal–Wallis và Mann–Whitney là phân tích độc lập ban đầu, không mô hình hóa ghép cặp. Bản cập nhật thống kê bổ sung Friedman trên các prompt có đủ ba mô hình; các replicate được lấy trung bình trong từng prompt×model trước khi ghép. Khi diễn giải chính thức cần xem xét giả định độc lập, phân phối phần dư, đồng nhất phương sai và độ đầy đủ của các cặp.

## Trạng thái thực nghiệm

Bộ câu hỏi, mã phân tích, kiểm thử và CI đã có trong kho. **Chưa có phản hồi thực nghiệm của DeepSeek/GPT/Gemini trong thư mục này**, vì vậy chưa có kết quả W hay kết luận H₀. Không được trình bày bộ khung, dữ liệu mô phỏng hoặc kết quả kiểm thử mã như kết quả benchmark thực tế.

Chỉ số ký tự mô tả đặc trưng bề mặt của văn bản đầu ra; không phải weights nội bộ, không tái tạo weights và không chứng minh ý thức, sinh học hay danh tính mô hình.
