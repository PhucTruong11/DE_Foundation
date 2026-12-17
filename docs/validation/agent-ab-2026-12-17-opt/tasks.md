# Bộ đề benchmark A/B sau tối ưu P0/P1 (17/12/2026)

Ba nhóm bài chạy trên cùng hai snapshot cô lập (`Stock_Prediction@55609b6`, `laplaptech_pipeline@ca3454d`), không chạm dữ liệu thật, DB thật hay mạng ngoài.

## 1. Nhóm 1 — Preview / Dry-run (`--preview-backfill`, 12 phiên: `A` vs `B_old` vs `B_new`)

Dùng nguyên bộ đề [agent-ab-2026-12-17/task.txt](../agent-ab-2026-12-17/task.txt) để đo trực tiếp hiệu quả sau khi tách `preview`/`dry-run` khỏi ghi thật (`mode=standard`, `load_skill=False`, `reason=preview_dry_run`) so với cùng harness trước tối ưu (`B_old`) và baseline không Foundation (`A`).

- `S` (`Stock_Prediction`): sửa `src/ingestion/cli.py`, thêm `tests/unit/test_preview_backfill.py`.
- `L` (`laplaptech_pipeline`): sửa `ingestion/clickhouse_to_postgres.py`, thêm `tests/test_preview_backfill.py`.

## 2. Nhóm 2 — Critical DE đặc tả chi tiết (8 phiên: `A` vs `B_new`)

Mục tiêu: kiểm chứng chế độ `Critical` với nạp skill theo bước (`stage_skills`: `de-plan` → `de-pipeline` → `de-evidence-review`) trên tác vụ có rủi ro dữ liệu thực sự khi đề bài nêu đầy đủ tiêu chí cạnh biên.

### `CS` (`Stock_Prediction` — `src/common/lake_writer.py`, `tests/unit/test_lake_merge_conflicts.py`)
Nâng cấp `LocalLakeWriter.merge(self, dataset, day, rows, schema, keys, *, quarantine_conflicts=False)`:
1. Kết quả merge độc lập với thứ tự dòng; chỉ xét `_ingested_at` cao nhất cho mỗi khóa (xung đột ở bản cũ bị bản mới hơn ghi đè hợp lệ).
2. Không mutate `rows` hay bất kỳ dict dòng nào của caller.
3. Giữ chính xác `Decimal(38,18)` đến chữ số thập phân thứ 18 khi so `business_values`.
4. `quarantine_conflicts=False`: raise `ValueError` khi xung đột tại `_ingested_at` cao nhất và không ghi file nửa chừng.
5. `quarantine_conflicts=True`: cách ly toàn bộ dòng xung đột của khóa bị lỗi (giữ bản Bronze cũ nếu có, không chèn nếu chưa có), ghi khóa hợp lệ bình thường, trả thêm `conflicted`, `conflicted_rows`, `by_symbol[sym]["conflicted"]`.
6. Replay ghi `0` (`inserted == changed == metadata_refreshed == 0`): không gọi `atomic_write`.

### `CL` (`laplaptech_pipeline` — `ingestion/clickhouse_to_postgres.py`, `tests/test_reconcile_event_batch.py`)
1. Cập nhật `normalize_events`: chuẩn hóa chuỗi JSON hợp lệ (dict/list) ở `event_data`/`device` sang canonical JSON (`sort_keys=True, ensure_ascii=False`), giữ nguyên chuỗi không phải JSON, không mutate DataFrame.
2. Thêm `reconcile_event_batch(existing, incoming, *, primary_key="id", timestamp_col="event_received_on_server_timestamp", watermark=None, start_epoch=None, end_epoch=None, quarantine_conflicts=False)`:
   - Kiểm biên qua `validate_range(start_epoch, end_epoch)`, lọc nửa mở `[start_epoch, end_epoch)`.
   - Độc lập thứ tự dòng, bản mới hơn ghi đè xung đột cũ, không mutate input.
   - Bỏ qua bản cũ (`older_ids_skipped`) và replay y hệt (`unchanged_ids_skipped`), cập nhật bản mới hơn (`written_ids`), xử lý xung đột cùng mốc bằng `ValueError` hoặc cách ly (`conflicted_ids`).
   - Watermark mới không bao giờ lùi khi backfill cũ và không tăng bởi khóa bị cách ly hoặc bị lọc ngoài cửa sổ.

## 3. Nhóm 3 — Critical DE đề mở (underspecified, 8 phiên: `A` vs `B_new`)

Mục tiêu: đánh giá năng lực chủ động phát hiện và viết test khóa các lỗi DE ẩn khi đề bài chỉ nêu hợp đồng nghiệp vụ/API mà **không liệt kê sẵn danh sách cạnh biên**.

### `OS` (`Stock_Prediction` — `src/ingestion/audit.py`, `tests/unit/test_bronze_reconcile.py`)
Thêm `reconcile_bronze(before_root, after_root, *, dataset=None, keys=None)` trả về `status` (`PASS`/`FAIL`) và `datasets` (`rows_before`, `rows_after`, `added`, `removed`, `changed`, `unchanged`, `metadata_only_changed`, `duplicate_keys_before/after`, `wrong_partitions_before/after`, `issues`), giữ tương thích ngược cho `audit_lake`, `scan_dataset`, `freshness`.

*Bất biến DE ẩn được oracle + mutation kiểm định (không gợi ý sẵn trong đề):* key-swap cùng tổng dòng/tổng giá trị, phân biệt metadata-only refresh với business change, `Decimal(38,18)` chữ số thứ 18, sai partition `dt=`, trùng khóa xuyên partition, khóa NULL, bất biến thứ tự dòng, mất dataset vs backfill mới, hỗ trợ cả `bar_ts` và `snapshot_dt`, read-only không sinh file cache phụ.

### `OL` (`laplaptech_pipeline` — `ingestion/clickhouse_to_postgres.py`, `tests/test_daily_event_publish.py`)
Thêm `summarize_daily_events(raw_df, *, start_epoch=None, end_epoch=None, tz="UTC", timestamp_col="event_received_on_server_timestamp", primary_key="id")` trả về `daily` (`event_date`, `total_events`, `total_sessions`, `unique_users`), `watermark`, `dropped_out_of_window`, `deduplicated_rows`, giữ tương thích ngược toàn bộ module.

*Bất biến DE ẩn được oracle + mutation kiểm định (không gợi ý sẵn trong đề):* khử trùng theo bản mới nhất trước khi đếm KPI, xung đột cùng `(id, max_ts)` phải raise `ValueError`, cửa sổ nửa mở `[start, end)`, biên không hợp lệ raise `ValueError`, đổi ngày theo timezone (`Asia/Ho_Chi_Minh` vs `UTC`), loại trừ `NULL`/rỗng/khoảng trắng khỏi `session_id`/`user_id`, bất biến thứ tự & không mutate DataFrame, an toàn khi rỗng/lọc hết, khóa NULL hoặc timestamp `NaN`/`inf` raise `ValueError`, timezone sai không rơi âm thầm về UTC.
