# Kế hoạch triển khai bộ DE cá nhân

**Mục tiêu** · Agent vào repo đọc quy tắc tối thiểu, chọn đúng skill, bàn giao bằng chứng cho dev. Người dùng có thể mang gói sang repo khác mà không cần cài plugin, không đẩy tài liệu tham khảo lên remote.

**Kiến trúc** · Một nguồn Markdown tại `rules/core.md`. Tệp hướng dẫn ở gốc chỉ trỏ tới nguồn này. Công cụ Python 3.10+ sao chép gói vào `.de-foundation` và bổ sung đường dẫn trong repo đích. Thư viện gốc đi theo nhánh riêng. Triển khai trong phiên này trên hai nhánh dev, không dùng dịch vụ hoặc dữ liệu thật.

| Bước | Phạm vi và tiêu chí nghiệm thu | Kiểm tra |
|---|---|---|
| A | `rules/`, `skills/`, `templates/`. Phân biệt đường đi Git, case, thiết kế, triển khai, tối ưu, debug, review. Có đường thay thế khi thiếu plugin | Kiểm tra từng SKILL.md, đi thử yêu cầu sửa logic, tối ưu và review |
| B | `domains/`, `library/`, README nhánh cá nhân. Phân tích funnel, nến, TVL, đối soát bằng phản ví dụ. Giữ xuất xứ | Kiểm link và diff của kho con, không thay PDF |
| C | `tests/test_adopt.py` trước `tools/adopt.py`. Mặc định chỉ xem, cài được vào thư mục tạm, giữ chỉ dẫn cũ, không nhân đôi, từ chối ghi đè thay đổi, không phát tán sách hoặc .env | `python -m unittest discover -s tests -p test_adopt.py -v` trước và sau triển khai |
| D | Adapter cho AGENTS, Claude, Gemini, Copilot, Cursor. Hướng dẫn cho agent khác và mẫu review từ dữ liệu giả lập | `python -m unittest discover -s tests -v`, kiểm tra bản sao, chạy ví dụ đúng/sai và đọc diff |

Không coi kiểm tra Markdown là bằng chứng agent đã thực thi đúng. Kiểm thử tích hợp từng client và chính sách trên GitHub cần môi trường riêng.

## Nhật ký triển khai

- [x] A · Một bảng chọn 9 skill trong `rules/core.md`. Đã kiểm tra cấu trúc của từng skill.
- [x] B · Bổ sung case theo domain, sổ tay và bản đồ nhánh thư viện. Giữ nguyên nội dung các PDF.
- [x] C · Đã tái hiện lỗi ghi dở khi đích có file tên `.github`. Thêm kiểm tra thư mục cha trước khi ghi. Ca hồi quy đã đạt.
- [x] D · Đã thử cài trên thư mục tạm, kiểm tra cài lặp và chạy test ở bản sao. Khi đổi kênh tính tiền trên bản sao có hai test đỏ đúng dự kiến. Phần tích hợp từng ứng dụng vẫn là NOT_RUN.
