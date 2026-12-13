# Market data · Có thể dùng hai nguồn để so sánh chưa?

**Người dùng** · Data analyst chuẩn bị báo cáo độ phủ theo sàn. Mục tiêu là xác định khoảng tin cậy của dữ liệu, không đưa ra quyết định giao dịch.

## Hợp đồng minh họa

Chỉ so cùng cặp cơ sở/định giá, cùng spot và cùng đơn vị. Khóa gồm venue, instrument đã chuẩn hóa, loại thị trường, interval và open time UTC. Giữ cả mã gốc, lúc lấy, trạng thái chốt, revision và nguồn. Xác nhận quy tắc sàn về khoảng không có giao dịch. Với derivative cần loại hợp đồng và multiplier riêng.

Lúc 10:16 UTC, hai nguồn phải có nến 5 phút đã hoàn tất cho `[10:00,10:15)` theo giả định ví dụ. Mỗi ô là close / base volume.

| Mở UTC | A | B |
|---|---|---|
| 10:00 | 100 / 4 | 101 / 5 |
| 10:05 | 100 / 0 có xác nhận | thiếu |
| 10:10 | 102 / 2 | 102 / 1 |
| 10:15 | đang mở | đang mở |

**Tính tay** · A có 3/3 nến, B có 2/3. Có 2 khoảng giao nhau. Chênh lệch tuyệt đối close so với A theo tỷ lệ là 1% và 0% trên hai khoảng này. Không điền nến B thiếu bằng giá trước hoặc số 0. Nến A có volume bằng 0 vẫn hiện diện. Báo cả mức độ phủ thay vì chỉ báo sai lệch giá.

## Kiểm tra trước công bố

1. Xác nhận UTC, start/end, nến đóng và SLA của mỗi nguồn. So với danh sách khoảng mong đợi theo chính sách sàn. Phân biệt phân trang bỏ sót, gián đoạn nguồn và kỳ hợp lệ không phát nến.
2. Kiểm tra low ≤ open và close ≤ high cùng với low ≤ close, open ≤ high, volume không âm, khóa không trùng. Giữ riêng base, quote và số giao dịch. Nếu tổng hợp 15 phút, chỉ tạo bản hoàn tất khi đủ thành phần theo hợp đồng.
3. Lặp trang giáp biên và thay một bản nến chưa đóng bằng bản chốt. So kết quả sau replay. Nếu dùng cho feature, chỉ lấy bản đã biết tại cutoff của từng quan sát.

**Quyết định mẫu** · Nếu báo cáo bắt buộc đủ 3/3, giữ lại kỳ của B để kiểm tra và gắn trạng thái thiếu. Nếu cho phép báo cáo một phần, ghi rõ 2/3 cùng khoảng bị loại. Muốn phân biệt lệch giá thật với lệch đồng hồ, so mốc mở và bản gốc trước khi thay đổi ngưỡng.
