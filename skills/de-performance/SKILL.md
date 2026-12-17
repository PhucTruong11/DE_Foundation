---
name: de-performance
description: Đo và tối ưu thời gian chạy, RAM, I/O hoặc chi phí pipeline theo mục tiêu. Dùng khi cần so sánh trước và sau mà vẫn bảo toàn dữ liệu.
---

1. Chọn một mục tiêu chính và rào chắn. Ví dụ giảm p95 từ 12 xuống 8 phút với cùng đầu vào, không tăng byte quét, không thay đổi tập khóa và tổng theo nhóm. Các số này chỉ minh họa.
2. Cố định phiên bản gốc, snapshot, khoảng, số worker, cache, tải đồng thời và cách đo. Tách cold/warm. Dùng [mẫu đo](../../templates/benchmark.md). Nếu thiếu baseline, ghi rõ chưa thể kết luận.
3. Đọc kế hoạch truy vấn hoặc profile và xác định bước chiếm tài nguyên. Chọn một giả thuyết theo [hướng dẫn](../../playbooks/performance.md), đổi một yếu tố, đo lại với cùng điều kiện và tính cả lỗi. Dùng [benchmark.py](../../tools/README.md) khi có cặp mẫu đo. Báo riêng khác biệt phạm vi kiểm và thời gian xử lý pipeline.
4. So dữ liệu hai chiều, null, precision, nhóm hiếm, bản đến muộn, replay và phạm vi ghi. Nếu sai, loại phương án dù nhanh hơn. Nếu chỉ đạt trên fixture, báo phạm vi đó.
5. Với pipeline, đo riêng khởi tạo, replay không đổi, incremental có dữ liệu mới và backfill. Đo chi phí kiểm nguồn, merge, audit, thời gian giữ khóa và commit khi có thể. Nếu tối ưu cache, chạy [R8](../../templates/dev-review.md#checklist-pipeline) trước khi chấp nhận kết quả.
6. Bàn giao số đo gốc/mới, chênh lệch, chi phí chuyển đổi, điều kiện giữ hoặc bỏ thay đổi và rollback. Nêu rõ phần chậm hơn, nguồn biến thiên và giới hạn phép đo. Không tự tăng tài nguyên dùng chung.
7. Khi tối ưu DAG, chốt trước đơn vị retry và mức quan sát phải giữ. [Tách chi phí điều phối](../../playbooks/performance.md#khi-dag-có-nhiều-task) và thử lỗi một nhánh. Nếu phương án nhanh nhất làm mất yêu cầu đó, báo nó như đối chứng riêng.
