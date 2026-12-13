# Bài thực hành · Có nên điều tra kênh app?

Đội vận hành nhìn thấy app thu ròng 80.000 VND, web 100.000 VND. Tổng khớp sổ. Trước khi yêu cầu đội app điều tra, hãy mở [5 dòng giao dịch giả lập](events.csv) và tự tính lại. Thử xác định ba điều sau.

1. Khoản hoàn thuộc kênh bán hay kênh tiếp nhận?
2. Giao dịch nào nằm đúng nửa đêm tại Việt Nam?
3. Có hai dòng hoàn, vậy khách nhận lại bao nhiêu tiền?

## Spec mẫu RET-01 · v1 · Chỉ dùng để luyện tập

**Quyết định.** Trước cuộc họp sáng, trưởng vận hành chọn kênh có khoản hoàn để kiểm tra. Không dùng số tiền thu ròng đơn lẻ để kết luận chất lượng của một kênh.

**Hợp đồng.** Mỗi sự kiện thanh toán thành công hoặc hoàn tiền thành công có `event_id` duy nhất. Số tiền là VND nguyên dương. Ghi nhận theo `sales_channel` của đơn gốc. `service_channel` chỉ cho biết nơi tiếp nhận giao dịch. Khóa đích là ngày nghiệp vụ × kênh bán. Thu ròng = tổng thanh toán − tổng hoàn. Chỉ tạo dòng cho kênh có hoạt động.

**Thời gian.** Ngày 01/12/2026 theo giờ Việt Nam (UTC+7), từ 00:00 đến trước 00:00 hôm sau. Cửa sổ UTC tương ứng `[2026-11-30T17:00Z, 2026-12-01T17:00Z)`. Nhận bản ghi có `ingested_at` trước 07:00 ngày 02/12 giờ Việt Nam, xếp ngày theo `event_at`. Giao dịch đến muộn sau mốc này cần quyết định điều chỉnh riêng.

**Thực hiện.** [aggregate.py](aggregate.py) đọc một snapshot đầy đủ đã giả lập. Lọc theo giờ nhận, gộp bản trùng toàn bộ nội dung trừ giờ nhận, từ chối cùng ID khác nội dung, chọn ngày sự kiện rồi cộng theo kênh. Tính lại toàn snapshot mỗi lần, không dùng watermark hay ghi kho. Nếu dữ liệu xung đột, dừng trước khi in báo cáo. Việc xác minh nguồn đã đầy đủ và phát hành thật nằm ngoài bài tập.

## Tự tính trước khi xem kết quả

| Sự kiện | Lý do | Web | App |
|---|---|---:|---:|
| p1 | Đúng đầu ngày, tính vào ngày 01/12 | +100.000 | 0 |
| p2 | Thanh toán trên app | 0 | +100.000 |
| r1 | Hoàn lúc 23:59, nhận sau nửa đêm nhưng trước giờ chốt. Đơn gốc bán qua web | −20.000 | 0 |
| r1 lặp | Cùng giao dịch, chỉ khác giờ nhận | 0 | 0 |
| p3 | Đúng đầu ngày 02/12, loại khỏi kỳ | 0 | 0 |
| **Kỳ vọng** | **Hai khóa, tổng 180.000 VND** | **80.000** | **100.000** |

Kết quả tính tay được lưu ở [expected.csv](expected.csv). [wrong.csv](wrong.csv) mô phỏng việc gán hoàn tiền theo kênh tiếp nhận. [correct.csv](correct.csv) là mẫu hợp lệ được đảo thứ tự dòng. Hai file này là dữ liệu minh họa cố định. Lệnh đầu dưới đây tính lại trực tiếp từ sự kiện.

## Tái hiện từ thư mục DE_Foundation

```powershell
python examples/retail/aggregate.py
python -m unittest discover -s tests -p test_retail.py -v
python tools/reconcile.py examples/retail/expected.csv examples/retail/wrong.csv --key day channel --value net_vnd
python tools/reconcile.py examples/retail/expected.csv examples/retail/correct.csv --key day channel --value net_vnd
```

## Bằng chứng mẫu cho reviewer

| ID | Input | Kỳ vọng | Kiểm tra |
|---|---|---|---|
| AC-01 | p1, p3 | Chỉ p1 được tính | `test_start_inclusive_end_exclusive` |
| AC-02 | Cả snapshot | Web 80.000, app 100.000 | `test_snapshot_matches_manual_oracle` |
| AC-03 | r1 và biến thể nhận đúng giờ chốt | Nhận trước mốc tính −20.000, đúng mốc loại | `test_late_refund_and_exclusive_cutoff` |
| AC-04 | Snapshot lặp và đảo thứ tự | Không thay đổi kết quả | `test_replay_and_reordering` |
| AC-05 | r1 cùng ID, đổi tiền | Báo lỗi xung đột | `test_conflicting_event_rejected` |
| NFR-01 | Ghi dở trên warehouse | Người đọc vẫn thấy bản tốt | NOT_RUN · không có warehouse trong bài |

Xem [các test](../../tests/test_retail.py) và [kết quả chạy cục bộ](evidence.md). Trong PR thật, liên kết đúng lần chạy trên SHA đang duyệt.

**Nhận xét nghiệp vụ.** Khoản hoàn phát sinh trên đơn web. Việc app tiếp nhận yêu cầu không chứng minh giao dịch bán qua app có vấn đề. Trước khi so sánh tỷ lệ hoàn theo kênh, cần thêm mẫu số và khoảng theo dõi tương đương của các đơn bán ra.
