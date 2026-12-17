---
name: de-pipeline
description: Triển khai hoặc kiểm tra ingestion, snapshot, CDC, dbt, chất lượng dữ liệu và publish. Dùng cho agent cần quy trình DE độc lập với plugin.
---

1. Theo một bản ghi thật được phép xem hoặc bản giả từ nguồn tới consumer. Đọc hợp đồng, schema, lock, runbook, test target. Chọn các dòng phù hợp trong [quy tắc pipeline](../../rules/pipeline.md).
2. Chốt cách khóa định danh sự kiện và bản sửa, thứ tự phiên bản, cursor, mốc chốt, cửa sổ đọc lại và phạm vi ghi. Phân biệt thiếu nguồn, rỗng hợp lệ, bản ghi loại, xóa và sửa về quá khứ.
3. So fixture đầu tiên, replay, bản muộn, ghi dở và retry. Dùng các [ca NFR](../../playbooks/non-functional.md) đúng rủi ro. So với đối chứng độc lập theo khóa, ngày và nhóm nghiệp vụ. Với CSV nhỏ, dùng [contract.py](../../tools/README.md) nếu cần so nhiều cột, đơn vị, độ chính xác hoặc watermark. Kỳ vọng phải chứa các kỳ cần có ngay cả khi output thiếu cả partition.
4. Nếu được giao thay đổi vận hành, xác định đích, cửa sổ, khóa, người đọc, điều kiện dừng và phục hồi trước khi chạy. Không tự kéo phạm vi sang dịch vụ dùng chung.
5. Chọn ca trong [checklist pipeline](../../templates/dev-review.md#checklist-pipeline). Với replay dùng R1–R4 và [ca hồi quy](../../tools/replay.py). Thử gửi riêng bản cũ vào đích có bản mới, kiểm cả payload, số ghi và mốc. Với decimal, chọn hai giá khác nhau nhưng cùng giá trị khi ép float. Với incremental và backfill dùng R5–R7. Kiểm R8 nếu có cache và R9 nếu đầu ra phụ thuộc thời gian. Chuyển số kỳ, khóa và quy tắc phiên bản sang domain thực.
6. Khi được phép chạy live, cô lập cả đích lẫn state, kiểm identity, giới hạn tài nguyên và lưu bằng chứng đã lọc trước khi dọn môi trường. So run log, task, số ghi và checkpoint với dữ liệu từng khóa. Báo nguồn → đích, phiên bản, thời điểm và kết quả từng lớp. Ghi NOT_RUN nếu chỉ kiểm mock hoặc bản lưu mà chưa kiểm DB thật.

7. Tách tiền điều kiện khỏi hành vi phải xử lý. Không suy thêm luật từ ví dụ. Với join, tính tay số dòng và tổng theo khóa cả khi hai dòng khác nhau có cùng số đo. Với lịch sử, phân biệt thời điểm biết và hiệu lực, kiểm ranh giới và đảo thứ tự khi hợp đồng cho phép.

## Khi ingest, build và publish tách bước

Chỉ mở [quy tắc theo ranh giới](../../rules/pipeline.md#khi-công-việc-chia-thành-nhiều-phần) liên quan. Với block dùng R10, artifact R11, DAG R12–R13, nhiều bảng R14, ngày dữ liệu R15.

- Trước khi chạy thật, phân biệt cập nhật nguồn với dựng lại từ Raw. Kiểm lịch đang chờ khi bật lại dịch vụ. Xác nhận graph đã làm bước nào để tránh trigger hoặc build trùng.
- Khi lỗi, xác định bước cuối đã commit và người đọc đang thấy bản nào. So release, run, attempt, đầu vào và phạm vi bị ảnh hưởng trước khi chọn bước retry. Tách bằng chứng trước sửa khỏi kết quả sau sửa.
