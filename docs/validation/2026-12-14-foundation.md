# Đánh giá DE_Foundation ngày 14/12/2026

**Quyết định đề xuất.** Giữ `reconcile.py` khi chỉ cần một cột số nguyên. Dùng [contract](../../tools/README.md) khi sai một cột ngoài tổng, sai đơn vị, mất độ chính xác hoặc lùi watermark có thể đổi quyết định. Kiểm độ phủ bằng tập khóa độc lập. Chi phí đo dưới đây là chi phí kiểm CSV.

## A và B · Nhận diện và tra bài học

Foundation dựa trên `3d5bdcd` cùng thay đổi local chưa commit lúc đo. Hai repo đã dùng link. Không thêm file vào repo đích.

| Dự án tại local | Trước · adopt với cả 5 agent | Sau · doctor | Bài học đối chiếu |
|---|---|---|---|
| Stock_Prediction `450dbc3` | Pending 0 | Đủ 5 trên máy và HEAD. Nhận diện market, DeFi, DuckDB, dbt, PostgreSQL và test replay | `stock-watermark` tại `b8279f8` |
| laplaptech_pipeline `88400db` | Pending 0, có cảnh báo ignore | Đủ 5 trên máy, strict FAIL vì HEAD chỉ có 4. Nhận diện event, ClickHouse, dbt, PostgreSQL | `lap-noop` tại `88400db` |

Đã mở đúng file bằng chứng và xác minh tên test tại revision của mỗi bài. Lệnh cũ đã cảnh báo ignore. Doctor thêm mã thoát cho kiểm tra Git nghiêm ngặt và gợi ý nơi đọc. LapLapTech giữ `/AGENTS.md` trong `.gitignore` theo chủ đích. Khi đổi máy cần khôi phục cấu hình local và checkout Foundation cùng vị trí tương đối. Kết luận dựa trên file, chưa kiểm từng ứng dụng AI.

## C và D · Bắt lỗi và chi phí đối soát

Windows, Python 3.13.15, một tiến trình, một lượt làm nóng mỗi bản, 30 lượt mỗi bên xen kẽ AB/BA. Cùng hai file trong mỗi cặp. Gốc đọc hai CSV với `reconcile.read_rows` rồi so dictionary theo khóa và một số nguyên. Mới dùng `contract.compare` cho toàn bộ cột đã chọn. Không tính xuất dữ liệu, import, khởi động Python, hash file hay chạy ETL. Đo riêng một lượt đỉnh heap Python bằng tracemalloc. p95 dùng hạng 29/30. Hai công cụ đều chấp nhận cả 30/30 lượt sạch trên mỗi bộ.

| Phạm vi | Lỗi phát hiện gốc → mới | Trung vị ms | p95 ms | Đỉnh heap byte | Tổng byte hai CSV |
|---|---:|---:|---:|---:|---:|
| Binance 1h · 1.200 khóa | 5/8 → 8/8 | 7,939 → 11,144 | 8,969 → 12,890 | 822.464 → 647.469 | 202.078 |
| Event · 15 khóa | 3/8 → 8/8 | 0,189 → 0,235 | 0,236 → 0,300 | 40.312 → 44.091 | 3.440 |

**Stock_Prediction.** Archive Binance 1h đã lưu ngày 12/12, lọc `[2026-12-10T00:00Z, 2026-12-11T00:00Z)`. Kiểm SHA-256 body và nến đóng trước thời điểm nhận. Dùng danh sách 50 mã active của seed và lưới độc lập 24 giờ UTC. So trực tiếp với một partition Parquet Bronze bằng PyArrow 25.0.1. Khóa gồm symbol, venue, interval, bar_ts. Cột gốc number_of_trades. [Hợp đồng 7 cột](../../examples/contracts/candles.json) kiểm thêm close và volume kiểu decimal(38,18). Không đánh giá các cột OHLCV còn lại hoặc độ mới ngày khác.

**LapLapTech.** Dùng `scripts/dev_fixtures.py` với đồng hồ cố định 12h ngày 10/12 giờ Việt Nam, gồm sự kiện qua nửa đêm và đầu tháng. Xác minh 15 ID tuần tự và bản lặp cuối giống hệt. Kỳ vọng lấy 15 dòng đầu, thực tế gọi `prepare_event_batch` trên cả 16 dòng, giữ session rỗng hợp lệ ở Raw. Khóa id, cột gốc received_epoch. [Hợp đồng 6 cột](../../examples/contracts/events.json) so thêm tên, session, thời gian nhận UTC và payload nguyên văn. Fixture có epoch giây nguyên. Host pandas 3.0.2, khác bản khóa 3.0.5. Chưa xác minh khâu ghi PostgreSQL.

**Phản chứng.** Thay một yếu tố mỗi lần trên bản sao. Cả hai bản bắt thiếu khóa, trùng khóa và sai cột số gốc. Với nến, cả hai còn bắt sai venue và bar_ts. Bản mới bắt thêm cột thừa trên cả hai bộ, sai close, volume, event_name, session_id, event_data và received_at. Tính cả trường hợp từ chối input sai schema. Đây là 16 ca chủ đích, không suy rộng tỷ lệ bắt lỗi ra production. [Test hồi quy](../../tests/test_contract.py) dùng dữ liệu giả cùng loại lỗi.

## Kiểm lại bằng chứng lịch sử ngày 13/12

- Stock_Prediction có 5 mốc Binance 1h. Trước replay, min và max bằng nhau lúc 10h UTC ngày 13/12 cho cả 5 mã. Đối chiếu mốc sau từ bản lưu PostgreSQL với kỳ vọng. Tổng số ghi từ merge bằng 0. Bản cũ báo 120 ở task nên FAIL. Bản sửa báo 0 nên PASS. Đối chiếu log merge với state đã lưu, chưa đo I/O vật lý trực tiếp.
- LapLapTech có 20 mẫu cho mỗi bản replay 5.000 ID không đổi. Đọc lại báo cáo cũ, trung vị 173,308 → 154,441 ms, WAL 1.901.480 → 15.984 byte. Công cụ trả NOT_RUN cho kết luận đầy đủ do mẫu thời gian thiếu bằng chứng data và state từng lượt. Đây là kết quả sửa loader trước đây.
- Test offline bổ sung đạt 36 ca ở Stock_Prediction và 6 ca BatchTests ở LapLapTech. Chưa chạy live, backfill thật, dbt hoặc Airflow. Chưa đo token, năng suất dev hay A/B giữa các mô hình AI.

## Tái hiện

Chạy `python -m unittest discover -s tests -v` tại Foundation để kiểm fixture độc lập. Xem [hướng dẫn CLI](../../tools/README.md). Trên máy đã đo, `tmp/de-abcd/prepare.py` tạo hai cặp CSV, `tmp/de-abcd/trial.py` đọc lại và lưu `results.json` gồm từng lượt, hash, kiểm tra lỗi và trạng thái. Các script tích hợp cá nhân, dữ liệu và kết quả thô ở ngoài Git. Khi đổi máy cần chuẩn bị lại hai trích xuất theo mô tả trên. Để chạy lại phần đo sau khi đã có CSV, dùng các lệnh sau.

```powershell
python tools/benchmark.py csv examples/contracts/candles.json tmp/de-abcd/stock-expected.csv tmp/de-abcd/stock-actual.csv --value number_of_trades
python tools/benchmark.py csv examples/contracts/events.json tmp/de-abcd/lap-expected.csv tmp/de-abcd/lap-actual.csv --value received_epoch
```
