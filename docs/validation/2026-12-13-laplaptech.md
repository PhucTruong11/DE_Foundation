# Thử nghiệm DE Foundation trên LapLapTech · 13/12/2026

**Kết luận** · Giữ đề xuất tối ưu ghi batch trên nhánh thử để dev review. Với 5.000 event, thời gian trung vị của bước replay giảm 58,75%. Chưa đủ dữ liệu để dự báo thời gian chạy DAG thật. Điểm hữu ích nhất của Foundation trong thử nghiệm là buộc tách kiểm tra độ đúng, đánh giá hiệu năng và khả năng cài lại trên máy khác.

## Câu hỏi và phạm vi

- LapLapTech đã có runbook, khóa writer, test rollback, fixture PostgreSQL và dbt. Foundation bổ sung trình tự đánh giá và công cụ đóng gói. Không tính các kiểm tra sẵn có thành kết quả do agent mới tạo.
- Bản gốc `e21a3da`, thử nghiệm trên `dev-foundation-trial`. Cài bộ từ Foundation `2482831`, sau đó bổ sung kiểm tra Git ignore và tương thích LF/CRLF cho công cụ.
- PostgreSQL 16.15 tạm, 1 CPU và 768 MiB mỗi container. Python 3.13.15 trên host, pandas 3.0.5, SQLAlchemy 2.0.52, psycopg2 2.9.12, dbt-core 1.12.3, dbt-postgres 1.11.0. Chỉ dùng dữ liệu giả lập. Không có nguồn ClickHouse thật hoặc DAG nào được chạy trong thử nghiệm.
- Thay đổi hành vi ghi duy nhất là bỏ `method="multi"` ở `write_frame` để dùng cách mặc định của pandas trên driver đang cài. Giữ nguyên giới hạn chunk, schema, khóa, xử lý version, transaction và lookback. Đo tác động của lựa chọn này trên stack hiện có. Không suy rộng sang driver khác.

## 1. So sánh A/B trên cùng dữ liệu

Đo toàn hàm `load_incremental_to_postgres` khi nạp lại một batch đã tồn tại, từ chuẩn hóa đến commit. Không tính trích xuất, đọc đối soát, dbt hoặc thời gian chờ scheduler. Một bảng riêng cho mỗi kích thước. Chạy xen kẽ thứ tự A/B và B/A, mỗi phương án có 2 lần làm nóng và 20 lần đo. p95 là mẫu thứ 19 sau sắp xếp. Thời gian tính bằng ms.

| Event | Trung vị cũ → mới | Giảm | p95 cũ → mới | Số cặp mới nhanh hơn |
|---:|---:|---:|---:|---:|
| 16 | 37,52 → 35,98 | 4,11% | 41,35 → 40,02 | 13/20 |
| 1.000 | 113,43 → 65,71 | 42,07% | 163,76 → 101,11 | 20/20 |
| 5.000 | 427,53 → 176,35 | 58,75% | 517,87 → 273,86 | 20/20 |

Cửa sổ giả lập lớn nhất từ 00:00:00,25 đến 01:23:19,25 ngày 01/12/2026 giờ Việt Nam. Mỗi lần so cả 7 cột và toàn bộ ID theo thứ tự, gồm null, Unicode và JSON. Không có sai khác trong 120 lần đo. Bản mới tiết kiệm khoảng 251 ms cho 5.000 event. Với 16 dòng, chênh lệch nhỏ và thiếu nhất quán.

## 2. Hồi quy và ngữ nghĩa

| Kiểm tra | Trước | Sau |
|---|---:|---:|
| Python có DB test và dashboard fixture | 65/65 | 66/66 |
| Model dbt / data test đạt | 31 / 47 | 31 / 47 |
| Dòng nguồn → ID Raw → event Silver | 16 → 15 → 14 | 16 → 15 → 14 |
| Số phiên duy nhất / phiên-ngày | 6 / 8 | 6 / 8 |
| Tổng thời gian fixture từ DB trống, một lượt mỗi bản | 14,17 s | 13,25 s |
| Riêng dbt build incremental của lượt này | 2,93 s | 3,04 s |

- Kiểm tra đủ 37 bảng/view theo số dòng, không có chênh lệch. Kiểm thêm giá trị KPI ngày trừ thời điểm động, toàn bộ funnel ngày, số ID, phiên và null. Kết quả khớp giữa hai DB trống ban đầu và một lần chạy lại trên DB đã có watermark. Không tuyên bố mọi cột của cả 37 quan hệ đã được đối chiếu.
- Dữ liệu fixture xuất hiện tại 30/11, 01/12, 12/12, 13/12/2026, giờ Việt Nam. Một ID lặp và một sự kiện thiếu session bị loại ở hai bước khác nhau. Watermark dựa trên timestamp server nhận, lookback 7.200 giây. Bản ghi ngoài khoảng này cần quy trình phục hồi riêng.
- Ngày 13/12 có 5 phiên, 4 xem chi tiết và 2 đến trang so sánh. Chỉ 1 phiên đạt cả hai nên reach từ tập xem chi tiết là 1/4 = 25%, không thể lấy 2/4. Không suy ra thứ tự hành vi hoặc tỷ lệ mua. Đây là ví dụ kiểm tra cách tính.
- Test bổ sung dùng 1.001 dòng và cố ý gây lỗi tại chunk thứ hai. Bản trước và sau đều giữ nguyên bảng cũ. Đây là kiểm tra bảo toàn hành vi.
- Fixture đầy đủ lấy thời điểm hiện tại khi chạy. Một lượt mỗi bản không đủ chứng minh cải thiện end-to-end. Không đo RAM đỉnh, WAL, độ trễ của nguồn thật hay cache dashboard trong thử nghiệm này.

## 3. Đánh giá bộ Foundation

| Khía cạnh | Bằng chứng | Quyết định |
|---|---|---|
| Dùng cùng quy tắc | 41 tệp trong gói và 5 đầu vào, giữ nguyên chỉ dẫn cũ | Giữ cơ chế chọn skill. Cần cấu hình client để đọc tệp |
| Khả năng mang sang máy khác | Ban đầu Git bỏ qua cả 4 CSV khiến clone thử gặp 5 lỗi. Sau ngoại lệ đúng tên, 12/12 test gói đạt | Cảnh báo file bị bỏ qua khi kiểm tra. Giữ AGENTS riêng của máy ở local |
| Chi phí đọc | 3 tệp cho hướng dẫn hiệu năng chiếm 8.052 byte, toàn bộ 33 Markdown trong gói là 90.318 byte | Chọn theo nhu cầu. Đây là số byte tài liệu, chưa đo token thực tế hoặc thời gian review |
| Chi phí bảo trì | Bản sao cần cập nhật thủ công, có cả ví dụ và test | Loại khỏi Docker context. Cân nhắc gói rút gọn nếu chỉ cần rule và skill |

Foundation hỗ trợ tìm và kiểm chứng một thay đổi. Số đo tốc độ đến từ thay đổi cách ghi. Chưa có thử nghiệm so hai agent có/không dùng Foundation với cùng tác vụ.

## 4. Đề xuất theo thứ tự

1. Review thay đổi nhỏ ở loader với [phiếu dev](../../templates/dev-review.md). Kiểm tra thêm trên batch có phân bố và bề rộng sát thực tế trước khi phát hành. Nếu gặp hồi quy, khôi phục cách ghi cũ rồi chạy lại cùng benchmark và test rollback.
2. Đánh giá tính nhất quán khi đọc Gold. Các bảng có thể được materialize ở thời điểm khác nhau. Nên thử tình huống lỗi giữa chừng và đo người dùng có nhìn thấy dữ liệu khác phiên bản hay không.
3. Đo số byte và thời gian tải dashboard lúc cache lạnh. Hiện ứng dụng đọc 12 bảng Gold và lọc ngày ở phía ứng dụng. Chỉ đẩy lọc xuống SQL nếu đo được lợi ích và giữ nguyên ngữ nghĩa KPI.
4. Đo phân bố độ trễ nguồn trước khi chỉnh lookback. Cửa sổ dài hơn có thể tăng ghi lặp, cửa sổ ngắn hơn có thể bỏ sót dữ liệu.

Tài liệu thực hành tại dự án đích gồm `scripts/benchmark_event_load.py`, `tests/test_ingestion.py` và `docs/validation/foundation-trial-2026-12-13.md`. Không phát hành runtime, không push LapLapTech và không thay đổi hệ thống Airflow dùng chung.
