# RET-01 · Kết quả chạy cục bộ ngày 13/12/2026

Python 3.13.15 trên Windows. Dữ liệu giả lập cho ngày 01/12/2026 UTC+7, chốt trước 07:00 hôm sau. Phiên bản làm việc chưa commit. Xem [Spec, cách tính tay và lệnh chạy](README.md).

| ID | Đầu vào | Kỳ vọng | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|
| AC-01 | Hai đầu cửa sổ | Chỉ p1 thuộc kỳ | Web 100.000, không có p3 | PASS |
| AC-02 | 5 dòng, 4 mã sự kiện | 2 khóa, tổng 180.000 | App 100.000, web 80.000 | PASS |
| AC-03 | Hoàn nhận trễ và bản thử đúng cutoff | Chỉ tính bản trước cutoff | −20.000 và tập rỗng ở lần thử đúng cutoff | PASS |
| AC-04 | 10 dòng sau khi nối bản đảo thứ tự | Kết quả như 5 dòng ban đầu | Hai kết quả bằng nhau | PASS |
| AC-05 | Thêm r1 với giá trị 999 | Từ chối xung đột | ValueError đúng trường hợp | PASS |
| NFR-01 | Lỗi ghi giữa chừng | Người đọc thấy bản tốt | Không có hệ lưu trữ trong bài | NOT_RUN |

**Kiểm tra khả năng bắt lỗi.** Trên bản sao tách riêng của [aggregate.py](aggregate.py), thay khóa lấy kênh từ `sales_channel` thành `service_channel`. Chạy trên cùng [events.csv](events.csv) rồi dùng [reconcile.py](../../tools/reconcile.py) so với [đáp án tính tay](expected.csv). Kết quả trùng với phép thử [wrong.csv](wrong.csv).

```text
expected rows=2 total=180000
actual   rows=2 total=180000
missing=0 extra=0 changed=2
FAIL
```

Mã thoát 1 là kết quả mong đợi cho bản sai. Mẫu [correct.csv](correct.csv) trả 0 với `changed=0`. Bộ kiểm thử gồm 5 test nghiệp vụ và 7 test công cụ, cả 12 đạt. Đây là bằng chứng cho bài tập cục bộ. Hiệu năng, quyền truy cập, tính đầy đủ của nguồn thật và hành vi công bố trên warehouse chưa được kiểm chứng.

## Phiếu review đã điền · RET-01

**Bản được kiểm** · Working tree, mã băm bên dưới. Trên bản sao độc lập, chạy `python -B -m unittest discover -s tests -p test_retail.py -v` trước và sau khi cố ý đổi một trường ở dòng 29. Dữ liệu giả lập và đáp án giữ nguyên.

| Vùng trong aggregate.py | Dev tự xác minh | Kết quả |
|---|---|---|
| Dòng 26 và 39 | r1 xảy ra trước nửa đêm, đến trước cutoff. p3 ở ngày kế tiếp | Bản gốc PASS. Không dùng ngày nạp để chia ngày nghiệp vụ |
| Dòng 29 và 40 | o1 bán qua web. Nhận hoàn tại app không đổi kênh bán | Bản gốc PASS. Bản cố ý sửa FAIL ở `test_snapshot_matches_manual_oracle` và `test_late_refund_and_exclusive_cutoff` |
| Dòng 35–38 | r1 lặp giữ nguyên nội dung trừ giờ nạp. r1 đổi tiền phải báo xung đột | PASS cho cả replay và xung đột |

**Nhận xét gửi tác giả nếu nhận bản sai** · Chặn AC-02 tại dòng 29. Với r1, web phải còn 80.000 VND và app 100.000 VND. Bản này làm đội vận hành điều tra nhầm kênh. Hãy lấy kênh bán gốc, giữ phản ví dụ và đính kèm kết quả so theo khóa sau sửa.

**Kết luận** · Bản gốc đủ bằng chứng cho bài tập. Bản cố ý sửa bị loại. Việc đưa vào hệ thống thật chưa được đánh giá. Dev cần kiểm tra tính đầy đủ của nguồn và thử lỗi publish trên môi trường có quyền trước khi phát hành.

## SHA-256 tại lần chạy

```text
8B6215082C27596DB6E3EA942C075CFBCEE31CF4699FBC82AAD93CA438E80F92  examples/retail/aggregate.py
34F0E0DF740F595076E3F71C0617BA201A5465135C49C181857D494AE33E2999  examples/retail/events.csv
4757032B4105B78996D5DB97657EB216BAC9C5C80FDD7A953D5A1363A7083BC2  tools/reconcile.py
5AA338B2C2A456BC789D232DBB4896DEAD920C6C861BE0BC57352293EBB644A3  examples/retail/expected.csv
```
