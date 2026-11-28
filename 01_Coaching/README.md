# 01_COACHING — Bộ đối chứng văn bản đa mô hình

Bộ câu hỏi gồm **100 prompt**, chia đều 20 prompt cho mỗi nhóm: khoa học tự nhiên; đời sống hằng ngày; triết học–tâm lý; kinh tế–xã hội; kể mạch nối. Mỗi prompt yêu cầu văn xuôi tiếng Việt 150–250 từ.

## Vật mang
- `cau_hoi_doi_chung.json`: nguyên văn 100 prompt và metadata.
- `schema_du_lieu.json`: hợp đồng dữ liệu phản hồi.
- `ke_hoach_thu_thap.json`: ma trận lấy mẫu DeepSeek/GPT/Gemini và điều kiện phiên sạch.
- `phan_tich_pythagoras.py`: làm sạch và tính chỉ số.
- `kiem_dinh_thong_ke.py`: ANOVA, Kruskal–Wallis, η² và Mann–Whitney U hiệu chỉnh Bonferroni.
- `test_phan_tich_pythagoras.py`: kiểm thử đơn vị.
- `QUY_TRINH_THU_THAP_VA_KIEM_DINH.md`: quy trình thực nghiệm.

## Thu thập
Mỗi prompt chạy trong phiên mới, không nạp hồ sơ cá nhân, tệp riêng, lịch sử hội thoại hoặc system prompt tùy chỉnh. Gửi nguyên văn cùng một prompt đến cả ba mô hình. Ghi chính xác model/version, provider, thời điểm UTC, temperature, seed nếu có, prompt_id và số lần lặp. Chọn trước một thiết kế: temperature 0.0 một lần hoặc temperature 0.7 ba lần độc lập. Không trộn hai thiết kế trong phân tích chính. System prompt nền tảng không quan sát được phải được ghi là biến không kiểm soát, không tuyên bố môi trường hoàn toàn giống nhau.

Lưu phản hồi nguyên văn trước khi phân tích. Không ghi API key, token hoặc dữ liệu cá nhân vào Git. Mỗi dòng JSONL chứa tối thiểu `model,prompt_id,topic,text`; metadata mở rộng theo schema.

## Cảnh báo định nghĩa chỉ số
Nhóm A–T và G–X chồng lấp tại G–T và bỏ Y–Z. Module vẫn tính đúng công thức được giao, đồng thời gắn cảnh báo. Không diễn giải chúng là hai nhóm ký tự bổ sung hoặc cân bằng nhau.

Chỉ số ký tự mô tả văn bản đầu ra; không phải weights nội bộ và không chứng minh ý thức, sinh học hay danh tính mô hình.
