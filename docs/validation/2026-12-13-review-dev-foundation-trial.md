# Review LapLapTech · dev-foundation-trial · 13/12/2026

**Cập nhật sau sửa.** Đã kiểm tra trên hai bản clone cục bộ sạch, LapLapTech `07433b9` và DE_Foundation `a58abc6`. Bốn vấn đề của lượt review đã được xử lý trên nhánh thử. Chưa push, merge hay phát hành runtime.

| Vấn đề | Trước | Sau và bằng chứng |
|---|---|---|
| Bàn giao | 52 thay đổi chưa stage, nhánh trùng develop | 4 commit cục bộ gồm batch `5fd30d4`, replay `8bbe15d`, benchmark `1ffc745` và hướng dẫn `07433b9` |
| Benchmark | Ép tham số pandas | Nạp 3 module khớp mã Git sau chuẩn hóa LF. 5 tải × 3 bản × 20 mẫu sau làm nóng. Đối chiếu 7 cột từng lần commit |
| Cài đặt | 41 file trong gói, gồm 33 Markdown, cộng 5 tệp hướng dẫn | [Dùng link](../../ADOPTION.md) bỏ bản sao trong pipeline. 4 tệp hướng dẫn được Git theo dõi, 1 AGENTS riêng. Cài lại trên clone sạch từ Pending 1 về 0, Git sạch. 25 test Foundation đạt |
| Replay 5.000 ID giống hệt | Bản batch ghi lại 5.000 ID. Trung vị 173,31 ms, WAL 1.901.480 byte | Bỏ qua cả 5.000, giữ nguyên dòng Raw. Trung vị 154,44 ms, WAL 15.984 byte. Khi thay 500 version chỉ ghi 500 ID |

**Giới hạn.** Khi cả 5.000 version đổi, trung vị tăng 1,49% và p95 tăng từ 193,23 lên 282,93 ms so với bản batch. Xem `docs/validation/foundation-trial-2026-12-13.md` và `docs/validation/foundation-replay-2026-12-13.json` trong LapLapTech để kiểm tra số đo và tái hiện.

**Kiểm chứng sau sửa.** PostgreSQL 16.15 Docker riêng, dữ liệu giả lập, không truy cập nguồn thật. Bản clone sạch qua 68 test Python, 31 model và 47 test dbt. Raw 15, Silver 14 event. Replay giữ số dòng của 37 quan hệ, kiểm tra biên đạt. Báo cáo cục bộ `dev-e2e-20261213T044444Z` và `late-bc3ede4a`. Trong 15 ca dữ liệu muộn, 12 ca được hỗ trợ. Ba giới hạn tái hiện gồm event ngoài lookback 2 giờ, Silver incremental sau khi chỉ backfill Raw và event hợp lệ chuyển thành không hợp lệ. Chưa đánh giá tải thật, SLA và publish trên môi trường dùng chung.

## Biên bản trước khi sửa

Tại thời điểm review ban đầu, nhánh chưa có commit riêng. Các bảng bên dưới ghi lại hiện trạng lúc đó.

Thực hiện theo [quy trình review](../../playbooks/review.md), [phiếu của dev](../../templates/dev-review.md) và [quy tắc đo hiệu năng](../../playbooks/performance.md). [Báo cáo thử nghiệm ban đầu](2026-12-13-laplaptech.md) và [120 số đo trực tiếp của lượt review](2026-12-13-review-dev-foundation-trial.json) là hai lần đo riêng.

## 1. Phát hiện và điều kiện đóng

| Mức | Vị trí | Bằng chứng, tác động | Điều kiện đóng |
|---|---|---|---|
| Chặn bàn giao | Git local của LapLapTech | `develop`, `origin/develop` đã lưu cục bộ và `dev-foundation-trial` cùng SHA `e21a3dabcbf06d7562aeb82628fb8e01e6152a3c`. So hai nhánh không có diff. 4 file sửa và 48 file mới chưa stage. Chỉ push ref hiện tại sẽ thiếu toàn bộ bản thử. | Tách phần loader và test, phần benchmark và báo cáo, phần cài Foundation thành các commit có thể duyệt riêng. Kiểm lại SHA và chạy lại test từ checkout sạch. |
| Cần sửa để dùng làm kiểm tra hồi quy | `scripts/benchmark_event_load.py:41–47` | Script ghi đè `kwargs["method"]` cho cả hai nhãn. Nếu bản thử vô tình trở lại `method="multi"`, nhánh đo `default` vẫn bị ép về `None` và vẫn có thể nhanh. Script hiện phù hợp cho so sánh tham số, chưa xác nhận phương án thực sự được sử dụng. | Chỉ ép tham số cho baseline hoặc chạy trực tiếp hai loader như lượt review. Kiểm tra khi hoàn nguyên, nhánh được đo cũng đổi hành vi. |
| Cần lưu ý khi nhân bản | `.gitignore:53`, `AGENTS.md` | `tools/adopt.py --check` báo `Pending 0` kèm cảnh báo Git bỏ qua AGENTS.md. Quy tắc cá nhân chỉ có trên máy cài. Bốn CSV mẫu đã được cho phép chính xác. | Giữ nguyên chỉ dẫn riêng tư. Ghi bước cài lại cho Codex trên máy khác hoặc dùng một tệp chỉ dẫn công khai đã loại nội dung riêng. |
| Giới hạn cũ, ngoài diff | `ingestion/clickhouse_to_postgres.py:266–285` | Replay cùng phiên bản, cùng nội dung vẫn xóa và ghi lại ID. Một lượt 5.000 ID giống hệt vẫn báo 5.000 ID ghi. Cách ghi mới giảm thời gian nhưng chưa giảm số lần ghi. | Trước khi thay đổi tiếp, đo WAL và lượng ghi. Kiểm riêng trường hợp ID trùng ở đích, phiên bản cũ và xung đột cùng timestamp. |

## 2. Bảng đối chiếu thay đổi

| Hạng mục | Trước | Sau tại working tree | Đánh giá |
|---|---|---|---|
| Ghi DataFrame, `ingestion/clickhouse_to_postgres.py:133–139` | Ép `method="multi"` | Dùng mặc định của pandas trên SQLAlchemy và psycopg2 | Tối ưu runtime duy nhất trong diff. Hàm dùng cho dimension, tạo event lần đầu và staging. Chỉ đo tốc độ replay event. |
| Chunk, transaction, watermark | Giới hạn 1.000 dòng và theo số cột, khóa theo bảng, lookback 7.200 giây | Giữ nguyên | Tránh đổi nghĩa dữ liệu để tăng tốc |
| `tests/test_ingestion.py:166–181` | Có kiểm tra rollback, chưa kiểm lỗi ở chunk sau | 1.001 dòng, null, Unicode, lỗi cố ý ở dòng 1.001 | Tăng độ phủ rollback. Không phải sửa lỗi đã xác nhận của bản gốc |
| Git và Docker | `*.csv` chặn cả mẫu. Chưa loại gói khỏi build context | Cho phép đúng 4 CSV mẫu. Loại gói và các chỉ dẫn agent khỏi Docker context | Bảo toàn bài tập. Chưa đo thời gian build hoặc kích thước image |
| Chỉ dẫn agent | Chỉ dẫn riêng theo dự án | Thêm 41 file trong gói cùng 5 điểm vào cục bộ | 12/12 test mẫu đạt. Chưa đo token hay mức tuân thủ từng client |

## 3. Kiểm chứng tốc độ độc lập

Đo cùng hàm `load_incremental_to_postgres` từ chuẩn hóa đến commit. Trích loader gốc bằng `git show develop:ingestion/clickhouse_to_postgres.py`, nạp bên cạnh bản local trên bản sao cô lập. Xác minh Git blob gốc `6a61b137045ab327b7b8068cf6d8b95188b6f4bd` và bản thử `64dd970bf627593b9a12de13fe574467007215c8`. Không thay thế `DataFrame.to_sql` khi đo.

| Event | Trung vị gốc → thử (ms) | Giảm trung vị | p95 gốc → thử (ms) | Cặp nhanh hơn | Giảm trung vị lần cũ |
|---:|---:|---:|---:|---:|---:|
| 16 | 25,25 → 24,82 | 1,71% | 28,78 → 28,18 | 14/20 | 4,11% |
| 1.000 | 98,59 → 48,50 | 50,81% | 197,78 → 159,80 | 17/20 | 42,07% |
| 5.000 | 392,06 → 151,55 | 61,34% | 518,03 → 180,03 | 20/20 | 58,75% |

**Diễn giải.** Ở 5.000 dòng tiết kiệm khoảng 241 ms mỗi lượt replay. Với 16 dòng chỉ chênh 0,43 ms. So trong từng lần đo vì tải máy khác nhau. Không cộng hai mức giảm. Chưa có kết luận về SLA toàn DAG hoặc lợi ích cho batch thực tế.

- PostgreSQL 16.15 tạm trên Docker, 1 CPU, 768 MiB, cổng localhost, database `laplaptech_pipeline_test`. Python 3.13, pandas 3.0.5, SQLAlchemy 2.0.52, psycopg2 2.9.12.
- Dùng cùng 7 cột và dữ liệu tổng hợp như script thử. Mỗi kích thước có một bảng riêng được nạp trước. Hai lần làm nóng và 20 lần ghi nhận mỗi phương án, thứ tự AB rồi BA xen kẽ. p95 theo hạng 19/20. Tỷ lệ tính từ số đo trước khi làm tròn.
- Dữ liệu lớn nhất ngày 01/12/2026 từ 00:00:00,25 đến 01:23:19,25 giờ Việt Nam. Mỗi ID một phiên bản, JSON, null, Unicode và timestamp phân số. Kiểm tra cả 7 giá trị theo ID và bộ đếm sau mỗi commit ngoài khoảng đo. Không có sai lệch. Chưa đo dữ liệu có phân bố và độ rộng như nguồn thật.

## 4. Nghiệm thu dữ liệu

| Tiêu chí | Trước, artifact cũ | Bản thử, chạy lại | Trạng thái |
|---|---|---|---|
| Python có DB và dashboard fixture | 65/65 | 66/66, gồm rollback chunk thứ hai | PASS |
| dbt và replay | 31 model, 47 test | 31 model, 47/47 test, kiểm tra biên đạt | PASS |
| Số dòng 37 quan hệ | Lấy từ báo cáo lúc 11:01 giờ Việt Nam | 0 quan hệ lệch so với báo cáo cũ. Replay không đổi số dòng | PASS |
| Đầu vào → Raw → Silver | 16 → 15 → 14 | 16 → 15 → 14. Một ID lặp, một event thiếu session | PASS |
| Phiên duy nhất / phiên-ngày | 6 / 8 | 6 / 8 trên 4 ngày có dữ liệu | PASS |
| Thời gian toàn pipeline, khóa ghi trên hệ dùng chung, tính nhất quán khi publish Gold | Chưa có đối chứng đủ | Không chạy hệ thật, không thay lịch | NOT_RUN |

Kiểm lại bằng `python -m scripts.run_dev_pipeline --source fixture` và `python -m unittest discover -s tests -v` trên bản sao. Lượt mới `dev-e2e-20261213T042325Z` so với dữ liệu lịch sử `dev-e2e-20261213T040122Z`. Thời điểm sự kiện gần nhất phụ thuộc giờ chạy. Đối chiếu số dòng và KPI chọn lọc, không khẳng định mọi cột của toàn kho giống nhau.

**Kiểm tra nghiệp vụ.** Ngày hoạt động theo giờ server nhận tại Asia/Ho_Chi_Minh là 30/11, 01/12, 12/12 và 13/12/2026. Có lần lượt 1, 1, 1 và 5 phiên trong ngày. Ngày cuối có 11 event, 4 phiên xem chi tiết, 1 trong 4 phiên đó cũng so sánh. Reach là 25%. Không thể suy ra hành trình theo thứ tự hoặc doanh số.

**Nếu cần quay lại** · Khôi phục tham số ghi cũ ở `write_frame`, chạy lại test rollback và đối soát trước khi phát hành. Ranh giới hiện tại vẫn theo transaction từng bảng. Tối ưu này không thay đổi cách công bố nhiều bảng Gold.
