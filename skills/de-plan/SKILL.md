---
name: de-plan
description: Chuyển yêu cầu DE nhiều bước hoặc mục tiêu hiệu năng thành Spec, kế hoạch triển khai có AC, ranh giới quyền và cách nghiệm thu.
---

1. Tra hợp đồng và hiện trạng. Tóm tắt người quyết định, vấn đề, thước đo gốc, mục tiêu, điều bất biến và phạm vi loại trừ. Tách mục tiêu độc lập nếu có thể nghiệm thu riêng.
2. Dùng [Spec](../../templates/spec.md) cho thay đổi ý nghĩa dữ liệu. Ghi giả định, ảnh hưởng tới lịch sử và người chốt. Chỉ hỏi điều chưa thể suy ra làm thay đổi hành vi, chi phí lớn hoặc quyền ghi.
3. Với việc nhiều bước, dùng [goal và plan](../../templates/goal-plan.md). Chia theo lát cắt có input → output, ghi file, test dự kiến đỏ, thay đổi nhỏ nhất, lệnh kiểm, phụ thuộc và rollback. Sắp bước giảm rủi ro cao trước.
4. Khi thực hiện, đối chiếu từng bước với AC. Nếu bằng chứng bác bỏ giả định, cập nhật quyết định, bước bị ảnh hưởng và test phải chạy lại. Không đổi ngưỡng để biến FAIL thành PASS.
5. Bàn giao bảng từng AC và mục chưa xác minh. Khi chỉ được giao lập kế hoạch, giữ nguyên source và runtime.
