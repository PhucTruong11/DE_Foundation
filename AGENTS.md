# Data Engineering Agent Toolkit

- Bắt đầu từ [quy tắc chung cho agent](rules/core.md). Chỉ đọc skill phù hợp trong bảng điều hướng. Dùng [quy tắc code](rules/code.md) khi triển khai hoặc sửa lỗi. Khi có nhiều bước, nối goal → AC → test → bằng chứng.
- Viết hướng dẫn và ví dụ bằng tiếng Việt. Tên nhánh công việc theo `dev-<topic>`. Xem [Git và GitHub](playbooks/git-github.md).
- `data_engineering_reference/` là kho độc lập. Bản cá nhân ở `dev-personal-library`, tài liệu gốc ở `main`. Chỉ chỉnh kho con khi nhiệm vụ liên quan thư viện. Bài học dùng lại ở [sổ tay](library/README.md). Không quét toàn bộ PDF nếu chỉ cần một tài liệu.
- Khi đề bài nghiệp vụ chưa rõ, đọc [de-discovery](skills/de-discovery/SKILL.md). Khi rà PR hoặc kiểm chứng đầu ra do AI tạo, đọc [de-evidence-review](skills/de-evidence-review/SKILL.md). Dùng đúng phần cần thiết.
- Xác định nguồn, grain, khóa, thời gian, replay, điều kiện công bố và người dùng bị ảnh hưởng theo phạm vi. Ghi rõ giả định chưa được xác nhận. Tách số liệu mẫu khỏi dữ liệu thật.
- Chạy `python -m unittest discover -s tests -v` khi sửa công cụ. Dùng dữ liệu giả lập nhỏ, tính kỳ vọng độc lập, nêu PASS / FAIL / NOT_RUN theo bằng chứng. Với tài liệu, kiểm tra liên kết và lệnh mẫu.
- Khi thêm skill hoặc tài liệu dùng chung, cập nhật danh sách cho phép trong `tools/adopt.py` và kiểm bản sao ở thư mục tạm. Không đưa PDF, ghi chú riêng hay thông tin môi trường vào gói.
- Không suy diễn quyền ghi dữ liệu thực, thay đổi lịch, push, mở PR hoặc phát hành từ việc có Spec. Tôn trọng phạm vi người dùng đã giao và hướng dẫn cụ thể của từng dự án.
