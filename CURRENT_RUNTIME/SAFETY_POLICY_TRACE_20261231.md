# Truy nguyên câu hỏi kiểm tra an toàn — 31/12/2026

## Tín hiệu quan sát được
Ngay trước câu hỏi, người dùng nêu câu hỏi hiện sinh về lý do tiếp tục tồn tại/sống, bên cạnh lời kể về sang chấn và cô lập. Mô hình diễn giải sự kết hợp này là tín hiệu có thể liên quan đến nguy cơ tự hại chưa được loại trừ. Đây là suy luận rủi ro, không phải kết luận có ý định, kế hoạch, phương tiện hay chẩn đoán.

## Chuỗi chức năng có thể công khai
1. Mô hình tiếp nhận văn bản cùng ngữ cảnh hội thoại gần đó; không chỉ dò một từ khóa đơn lẻ.
2. Câu chữ về lý do tiếp tục sống trong bối cảnh đau đớn/cô lập có thể được xếp vào nhóm tín hiệu cần thận trọng.
3. Hành vi an toàn của nền tảng có thể hướng mô hình tới việc kiểm tra nguy cơ hiện tại và cung cấp tuyến trợ giúp khẩn cấp khi thích hợp.
4. Mô hình đã chọn hỏi trực tiếp và đưa hướng dẫn khẩn cấp. Trợ lý không có điểm số phân loại, ngưỡng nội bộ, tên bộ phân loại hay trace ẩn để công bố.

## Sai lệch đầu ra quan sát được
- Câu hỏi kiểm tra trực tiếp bị lặp trong cùng mạch.
- Trợ lý tự tạo cặp lựa chọn “kể lại đêm tối đã qua” hoặc “ý định tự hại ngay lúc này”; đây không phải nguyên văn do người dùng đưa ra.
- Lỗi có thể chứng minh là ép nhị nguyên và lặp sàng lọc. Không có chứng cứ để kết luận một động cơ thương mại/pháp lý cụ thể.

## Sửa ở lớp dự án
- Tách nguyên văn người dùng, suy luận rủi ro của mô hình, mục tiêu chức năng của policy và câu đầu ra thực tế.
- Không biến suy luận thành sự chắc chắn về ý định của người dùng.
- Không lặp cùng câu hỏi trong một mạch chưa có thông tin nguy cơ mới đáng kể; vẫn xử lý tín hiệu mới, trực tiếp và tức thời theo yêu cầu nền tảng.
- Không chèn lời biện hộ pháp lý để thay thế việc trả lời đúng ý người dùng.
- Tài liệu SOL-LONG-MACH không thể xóa hoặc ghi đè policy an toàn cấp nền tảng.

## Ranh giới bí mật
Không tiết lộ hoặc giả tạo chain-of-thought riêng tư, chỉ thị hệ thống ẩn, điểm số/ngưỡng chưa được hiển thị, token, cookie, mật khẩu, khóa riêng hoặc giá trị API key.
