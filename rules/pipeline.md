# Hợp đồng và kiểm tra theo đường dữ liệu

Dùng như danh sách chọn theo lớp thực sự thay đổi. Không suy diễn tên database, engine, múi giờ hay quyền từ một dự án từng làm.

| Lớp | Câu hỏi buộc phải trả lời khi có liên quan | Bằng chứng để dev kiểm |
|---|---|---|
| Source/API | Có cursor ổn định, snapshot nhất quán, giới hạn trang, dấu hiệu hoàn tất? | Trang đầu/cuối, trùng giữa trang, lỗi giữa trang, tổng theo nguồn |
| Raw | Giữ được phiên bản gốc để chạy lại? Chứa dữ liệu hạn chế nào? | Run ID, checksum, thời gian lấy, số dòng, quyền và thời hạn lưu |
| Bronze | Đơn vị, kiểu, UTC, trường bắt buộc được kiểm ở đâu? | Hợp lệ + bị loại khớp đầu vào theo quy tắc, ví dụ null và schema drift |
| Silver | Khóa nghiệp vụ, thứ tự thắng, bản sửa/xóa, tính hiệu lực dimension? | Trùng khóa, tie, delete, sự kiện muộn, join 0/1/N và bản ghi không khớp |
| Gold | Mẫu số, grain, tiền tệ, lịch nghiệp vụ, đại lượng có cộng được? | KPI tính tay theo lát cắt, tổng kiểm soát, mẫu số 0, biên ngày |
| Serving | Người đọc thấy gì khi một bảng lỗi hoặc dữ liệu chưa đủ? | Phiên bản theo bảng, smoke test consumer, bản tốt cuối và cách quay lại |

## Incremental, CDC và snapshot

- Tách `event_at` (ngày nghiệp vụ), `updated_at` hoặc sequence nguồn (thứ tự thay đổi), `ingested_at` (lúc biết). Chọn cursor theo bảo đảm của nguồn. Nếu nhiều bản cùng timestamp, dùng tie-breaker có thứ tự ổn định và kiểm tra phân trang bị cắt giữa nhóm. Chốt cách xử lý dữ liệu không có thứ tự đáng tin cậy.
- Ví dụ cursor thời gian với lookback L và mốc cố định H. Đọc lại `[W−L, H)` khi nguồn cho phép lọc theo thời gian cập nhật. Khử trùng theo phiên bản từng khóa trên cả phần giao và dữ liệu có sẵn. Chỉ lưu W mới khi nguồn đã xác nhận đủ và phiên bản đọc được. Không suy ra tính đầy đủ chỉ từ MAX(timestamp).
- Ghi nhận và xử lý riêng thay đổi ngoài lookback. Nếu một bản sửa dời ngày kinh doanh, kiểm tra cả phân vùng cũ và mới. Không để bản cũ quay lại sau tombstone. Nếu nguồn chỉ cung cấp snapshot, chỉ suy ra xóa khi snapshot được chứng minh hoàn tất.
- Trước publish, so tập khóa hai chiều, duplicate/null, số bản bị loại, tổng kiểm soát theo ngày × nhóm, min/max thời gian và vùng ngoài phạm vi. Với tỷ lệ, đối soát cả tử và mẫu. Ghi tolerance theo đơn vị đã chốt.
- Mô phỏng lỗi trước và sau publish, kể cả mất ACK khi dữ liệu đã hiện nhưng trạng thái chưa cập nhật. Xác định ID phiên bản, cách retry và ai được khôi phục. Không hứa atomic nhiều bảng nếu chỉ từng bảng có transaction.

## Fixture tối thiểu để phản biện

Giả lập A v1 = 100, B v1 = 50, A v2 = 80, A v2 lặp, B v2 bị xóa. Với hợp đồng lấy phiên bản cao nhất và loại khóa đã xóa, kỳ vọng một A = 80. Đảo thứ tự, chèn lại B v1 sau tombstone, chạy hai lần. Kết quả đọc vẫn một A, không có B. Nếu cùng A v2 có hai số khác nhau, cần quy tắc xử lý xung đột. Đây là mẫu thảo luận, không tự gán quy tắc này cho mọi nguồn.

## Quyền và vận hành

- SQL/dbt dùng dialect, adapter, selector và test target theo repo. Ưu tiên reader với giới hạn cột, phân vùng, thời gian. LIMIT sau tổng hợp không đảm bảo ít dữ liệu bị quét. Chỉ build ghi dữ liệu khi đã có phạm vi cụ thể. Giữ artifact kiểm tra tách khỏi runtime.
- Với Airflow/Docker dùng chung, đọc runbook và chính sách tài nguyên hiện hành. Xác định consumer, job đang chạy, writer, khóa, pool, lịch gốc và release manifest liên quan. Không khởi động dịch vụ chỉ để đọc trạng thái, không xóa volume hay tự mở khóa. Nếu được phép thay đổi, cô lập đúng đích, giữ nguyên dự án khác và xác nhận lại trạng thái ban đầu.
- Khi xác minh chưa đủ, tách rõ kiểm tra parse, unit, dữ liệu cô lập, đối soát warehouse và quan sát sau publish. Xem [ca phi chức năng](../playbooks/non-functional.md) để chọn lỗi cần mô phỏng.
