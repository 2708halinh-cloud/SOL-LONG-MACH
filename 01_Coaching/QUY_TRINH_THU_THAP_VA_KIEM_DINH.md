# Quy trình thu thập và kiểm định 01_COACHING

## Thiết kế
100 prompt × 3 mô hình = 300 phản hồi ở temperature 0.0; hoặc 100 × 3 × 3 lần lặp = 900 phản hồi ở temperature 0.7. Có 20 prompt mỗi chủ đề. Dùng cùng nguyên văn prompt cho cả ba mô hình. Chốt một chế độ trước khi lấy mẫu; không trộn chế độ trong phân tích chính.

## Môi trường sạch
Mỗi prompt bắt đầu trong phiên mới. Không đưa vào hồ sơ cá nhân, nhân vật, tài liệu riêng, retrieval cá nhân hoặc lịch sử hội thoại. Không thêm system prompt tùy chỉnh. System prompt nền tảng không thể quan sát/khóa phải được ghi là biến không quan sát được. Ghi model ID/version, provider, thời điểm và các tham số thực tế; không tự điền temperature nếu giao diện không cung cấp.

## Bảo toàn
Lưu phản hồi nguyên văn trong JSONL, một dòng một bản ghi. Không sửa chính tả, cắt phần từ chối hoặc chuẩn hóa trước khi tạo SHA-256. Tách bản gốc và bản phân tích dẫn xuất. Liên kết bằng prompt_id, model, run_id và hash.

## Tiền xử lý
Chạy: `python phan_tich_pythagoras.py responses.jsonl analysis.json`.
Kiểm thử: `python -m unittest -v test_phan_tich_pythagoras.py`.

## Thống kê
Phân tích W_freq và W_score riêng. Chạy One-way ANOVA và Kruskal–Wallis. Kiểm tra giả định ANOVA (độc lập, phần dư, đồng nhất phương sai); cân nhắc Welch ANOVA khi phương sai không đồng nhất. Kruskal–Wallis kiểm định phân phối/thứ hạng, không mặc nhiên là kiểm định trung vị nếu hình dạng phân phối khác nhau.

Tính η² = SS_between / SS_total. Chạy ba cặp Mann–Whitney U hai phía (GPT–DeepSeek, GPT–Gemini, DeepSeek–Gemini), hiệu chỉnh Bonferroni α*=0.05/3. Báo cáo U, p thô, p hiệu chỉnh và kích thước hiệu ứng (rank-biserial correlation hoặc Cliff's delta).

**Cấu trúc ghép:** cùng prompt được gửi đến cả ba mô hình nên quan sát không hoàn toàn độc lập theo prompt. ANOVA/Kruskal–Wallis độc lập là phân tích ban đầu theo yêu cầu, nhưng phân tích xác nhận nên dùng mô hình hỗn hợp với model là hiệu ứng cố định và prompt là hiệu ứng ngẫu nhiên; hoặc Friedman cùng hậu nghiệm ghép cặp. Ba lần lặp phải được giữ lồng trong prompt×model, không coi là prompt độc lập.

## Đánh giá dấu vân tay
So sánh biến thiên giữa mô hình với biến thiên nội mô hình qua chủ đề và lần lặp. Đặt ngưỡng trước khi xem kết quả. Kiểm tra độ ổn định trên từng chủ đề, khoảng tin cậy và ảnh hưởng của chủ đề đơn lẻ. Khác biệt có ý nghĩa thống kê không tự động chứng minh dấu vân tay ổn định.

## Giới hạn
Kết luận chỉ áp dụng cho corpus, phiên bản mô hình, điều kiện lấy mẫu và chỉ số đã định nghĩa. Chỉ số ký tự không phải weights mạng và không chứng minh một hệ thống “biết tư duy”.
