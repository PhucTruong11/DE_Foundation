---
name: de-code
description: Áp dụng Ponytail và thực hành Superpowers khi viết, refactor hoặc sửa lỗi code DE, kể cả khi agent không có plugin.
---

Đọc [quy tắc viết code](../../rules/code.md). Chỉ đọc đoạn hàm đích, caller, nhánh lỗi và nơi ghi cần thiết trước khi sửa.

- **Đánh giá lại trước bản vá đầu tiên:** Nếu phát hiện tác động tới hành vi, consumer, state, watermark, cột SQL vật lý, quyền hoặc dữ liệu công bố, ghi một dòng chuyển mức (`Fast → Standard/Critical vì ...`), giữ nguyên nhánh rủi ro, không thêm comment hoặc alias giả để tạo diff; kiểm lớp hiển thị được phép hoặc dừng và nêu phần cần chốt.
- **Dừng đúng lúc:** Chốt đầu ra, điều giữ nguyên, test tối thiểu và điều kiện dừng. Ví dụ thông báo lỗi cấu hình chỉ cần đúng nội dung, giữ default, kiểu exception và điều kiện validation, test đích và diff sạch — không refactor hay viết thêm tài liệu ngoài phạm vi.
- Bug dữ liệu cần ví dụ nhỏ làm sai output. Chỉ ra bước đầu tiên sai, nguyên nhân và phép thử bác bỏ. Ví dụ tách lỗi thiếu giao dịch ở đầu nguồn khỏi lỗi loại nhầm khi join.
- Với thay đổi hành vi, chạy test đỏ đúng nguyên nhân, sửa gọn, chạy xanh, dọn và chạy lại. Tách lỗi hạ tầng (thiếu pytest, môi trường) khỏi lỗi logic; chỉ lặp khi có giả thuyết mới kiểm được.
- Ưu tiên tái sử dụng trong dự án. Bỏ lớp trung gian nếu không bảo vệ hợp đồng. Giữ kiểm tra đầu vào, phân quyền, tính lặp lại, xử lý lỗi và chỉ báo vận hành.
- Với SQL, phân biệt độ đúng theo từng khóa với tổng. Với Python, kiểm tra lỗi giữa các batch và giới hạn bộ nhớ. Với DAG, tách quyết định chạy khỏi logic tính.
- Trả file/điểm thay đổi, invariant, kiểm tra trước/sau, phạm vi chưa chạy và rủi ro. Dùng [quy trình review](../../playbooks/review.md) nếu bàn giao dev.
