# So sánh hiệu năng · <AC/NFR>

Giả thuyết <…>. Thay đúng một yếu tố <…>. Mục tiêu và điều kiện loại <…>. Bản gốc/đề xuất, hardware, worker, tải đồng thời, cache, snapshot, độ lệch khóa, phiên bản, lệnh và thứ tự chạy <…>.

| Kịch bản / cache | Gốc → mới, cùng đơn vị | Chênh lệch | Thành công / tổng mỗi bản | RAM đỉnh | Byte đọc / dòng ghi | Sai lệch dữ liệu và state | Bằng chứng |
|---|---|---|---|---|---|---|---|
| Khởi tạo chưa có cache | | | | | | | |
| Replay giống hệt có cache | | | | | | | |
| Incremental có khóa mới và lookback | | | | | | | |
| Backfill vào khoảng còn thiếu | | | | | | | |

Dùng bảng riêng cho fixture, archive cố định và live. Bỏ dòng không liên quan và thêm tải đặc thù. Ghi số lần chạy, cửa sổ, tài nguyên, mức song song, phạm vi tính giờ, trạng thái cache ứng dụng và hệ điều hành. Ghi số đo từng lượt khi mẫu nhỏ. Với nhiều lần lặp, nêu trung vị và cách tính p95 nếu dùng. Một lần chạy chỉ cho số đo của lượt đó.

Với thời gian, tỷ lệ giảm bằng `(gốc − mới) / gốc × 100%`. Nếu gốc bằng 0, chỉ báo chênh lệch tuyệt đối. Tách ảnh hưởng mạng khi hai bản gọi nguồn riêng. Ghi rõ lần đầu chậm hơn nếu có và mức tiết kiệm cần để bù chi phí đó.

Đối chiếu bản gốc và bản mới với kỳ vọng độc lập. Ghi số nhận, loại, thêm, sửa, chỉ đổi metadata, bỏ qua, chưa ghi và checkpoint trước/sau. Đối chiếu cả báo cáo với thao tác thực ở đích theo [checklist pipeline](dev-review.md#checklist-pipeline).

Chênh lệch tuyệt đối và tương đối <…>. Cách xử lý timeout, biến thiên và ngoại lệ <…>. Kiểm tra replay, dữ liệu muộn, ghi dở <…>. Quyết định giữ, bỏ hoặc cần đo thêm, phạm vi áp dụng và cách quay lại <…>.
