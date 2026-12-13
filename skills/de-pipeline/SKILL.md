---
name: de-pipeline
description: Triển khai hoặc kiểm tra ingestion, snapshot, CDC, dbt, chất lượng dữ liệu và publish. Dùng cho agent cần quy trình DE độc lập với plugin.
---

1. Theo một bản ghi thật được phép xem hoặc bản giả từ nguồn tới consumer. Đọc hợp đồng, schema, lock, runbook, test target. Chọn các dòng phù hợp trong [quy tắc pipeline](../../rules/pipeline.md).
2. Chốt cách khóa định danh sự kiện và bản sửa, thứ tự phiên bản, cursor, mốc chốt, cửa sổ đọc lại và phạm vi ghi. Phân biệt thiếu nguồn, rỗng hợp lệ, bản ghi loại, xóa và sửa về quá khứ.
3. So fixture đầu tiên, replay, bản muộn, ghi dở và retry. Dùng các [ca NFR](../../playbooks/non-functional.md) đúng rủi ro. So với đối chứng độc lập theo khóa, ngày và nhóm nghiệp vụ. Với số nguyên trong CSV nhỏ có thể dùng [công cụ](../../tools/README.md).
4. Nếu được giao thay đổi vận hành, xác định đích, cửa sổ, khóa, người đọc, điều kiện dừng và phục hồi trước khi chạy. Không tự kéo phạm vi sang dịch vụ dùng chung.
5. Báo nguồn → đích, phiên bản, thời điểm và kết quả theo từng lớp. Ghi NOT_RUN cho lớp chưa chạy và nêu lý do.
