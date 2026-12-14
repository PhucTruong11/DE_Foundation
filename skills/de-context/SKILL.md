---
name: de-context
description: Giảm lượng context và token khi repo lớn, log dài hoặc khi đổi agent. Giữ bằng chứng, chỉ dẫn và rủi ro còn mở.
---

1. Bắt đầu bằng mục tiêu, 1–3 đường dẫn có khả năng quyết định câu trả lời, chỉ dẫn áp dụng và diff liên quan. Dùng [route.py](../../tools/route.py) với `--json` khi cần chọn skill cho nhiệm vụ. Gửi phần `prompt` cho agent xử lý việc hẹp. Kiểm lại lựa chọn với hợp đồng, mở rộng khi cần. Tránh gửi lại cả playbook nếu chỉ cần một ca.
2. Với PDF đọc mục lục và trang liên quan. Với log giữ run ID, lỗi đầu tiên có nguyên nhân, vài dòng quanh lỗi, mã thoát và số ca bị bỏ qua. Với warehouse chọn cột, khoảng thời gian và nhóm nhỏ. Tránh in payload hoặc môi trường.
3. Không nạp cả thư viện skill. Dùng một skill chính, thêm phần bổ trợ có lý do. Tái sử dụng bản tóm tắt gắn SHA hoặc dấu thời gian. Sau khi code đổi, đọc lại phần đã đổi và chạy lại kiểm tra bị ảnh hưởng.
4. Khi bàn giao, dùng [mẫu ngắn](../../templates/handoff.md). Giữ đường dẫn tới bằng chứng thay vì chép log. Đừng bỏ thất bại, bước cần quyền và giả định chưa chốt. Việc nhỏ chỉ cần trả kết quả.
5. Khi người dùng yêu cầu đo, ghi token vào/ra từ số liệu công cụ nếu có. Nếu thiếu, báo số byte, file hoặc dòng đã đọc dưới tên chỉ báo thay thế. Không quy đổi thành token hay công bố phần trăm tiết kiệm khi chưa đo.
