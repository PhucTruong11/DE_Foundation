---
name: de-code
description: Áp dụng Ponytail và thực hành Superpowers khi viết, refactor hoặc sửa lỗi code DE, kể cả khi agent không có plugin.
---

Đọc [quy tắc viết code](../../rules/code.md). Xác định caller, nhánh lỗi và nơi ghi trước khi sửa.

- Bug dữ liệu cần ví dụ nhỏ làm sai output. Chỉ ra bước đầu tiên sai, nguyên nhân và phép thử bác bỏ. Ví dụ tách lỗi thiếu giao dịch ở đầu nguồn khỏi lỗi loại nhầm khi join.
- Với thay đổi hành vi, chạy test đỏ đúng nguyên nhân, sửa gọn, chạy xanh, dọn và chạy lại. Không coi dependency thiếu là thành công của bước đỏ.
- Ưu tiên tái sử dụng trong dự án. Bỏ lớp trung gian nếu không bảo vệ hợp đồng. Giữ kiểm tra đầu vào, phân quyền, tính lặp lại, xử lý lỗi và chỉ báo vận hành.
- Với SQL, phân biệt độ đúng theo từng khóa với tổng. Với Python, kiểm tra lỗi giữa các batch và giới hạn bộ nhớ. Với DAG, tách quyết định chạy khỏi logic tính.
- Trả file/điểm thay đổi, invariant, kiểm tra trước/sau, phạm vi chưa chạy và rủi ro. Dùng [quy trình review](../../playbooks/review.md) nếu bàn giao dev.
