# Ca kiểm thử phi chức năng cho pipeline

Chọn theo hậu quả thực tế. Các con số dưới đây là ví dụ để thương lượng. Viết ngưỡng, môi trường, khối lượng và khoảng đo vào Spec trước khi chạy. Mô phỏng lỗi trên fixture hoặc môi trường cô lập.

| Ca | Cách kiểm tra | Điều kiện đạt minh họa | Khi không đạt |
|---|---|---|---|
| NFR-01 · Đúng giờ | Cho một nguồn đến sau cutoff, ghi thời điểm nguồn đủ và thời điểm đọc được | 29/30 ngày đủ dữ liệu trước 07:00 giờ nghiệp vụ. Mọi ngày thiếu đều có cảnh báo trước 07:05 | Hiện ngày cập nhật cuối, báo chủ nguồn, không ghi 0 thay thiếu |
| NFR-02 · Tải và chi phí | Chạy 20 lần trên cùng cấu hình với 2 lần tải đỉnh, gồm một khóa chiếm 60% số dòng | p95 ≤ 12 phút và ≤ 5 GiB quét/lần. Kết quả trùng bộ chuẩn | Xem phân vùng, join phình, khóa lệch. Giới hạn truy vấn trước khi thử lại |
| NFR-03 · Retry | Lặp cùng batch hai lần, mô phỏng timeout sau commit trước khi nhận ACK | Sau replay cùng tập khóa, cùng giá trị, mỗi sự kiện chỉ tác động một lần | Đối chiếu batch ID với phiên bản đã ghi trước khi retry |
| NFR-04 · Ghi dở | Dừng sau write, sau audit, ngay sau publish trước cập nhật checkpoint | Người đọc chỉ thấy bản cũ hoặc bản mới đầy đủ. Không có checkpoint vượt dữ liệu | Giữ bản tốt, khôi phục checkpoint tương ứng, đối soát trước khi mở đọc |
| NFR-05 · Ghi chồng | Hai writer thử cùng phân vùng, một writer khác ở vùng độc lập | Chỉ một phiên bản hợp lệ thắng, bên thua báo xung đột. Vùng khác không bị ghi đè | Dừng writer xung đột theo runbook, xác định chủ khóa và phiên bản. Không tự gỡ khóa |
| NFR-06 · Nguồn rỗng | So ba tình huống có manifest 0 dòng, thiếu manifest và manifest khai 10 nhưng nhận 9 | Chỉ trường hợp đầu được xử lý theo chính sách rỗng. Hai trường hợp sau giữ bản tốt | Kiểm tra completeness, cách ly batch và báo chủ nguồn |
| NFR-07 · Schema | Thêm cột tùy chọn, bỏ khóa, đổi kiểu tiền thành chuỗi lỗi | Cột tùy chọn theo chính sách. Batch thiếu khóa hoặc lỗi tiền không được công bố âm thầm | Lưu số lỗi theo loại, cách ly theo quyền, phối hợp chủ hợp đồng |
| NFR-08 · Riêng tư | Dùng email giả làm dấu, kiểm tra log lỗi, file xuất và quyền đọc bằng vai trò thử nghiệm | 0 dấu nhận diện ở nơi bị cấm. Vai trò ngoài phạm vi không đọc được | Ngừng chia sẻ artifact, báo người phụ trách và kiểm tra lại quyền |
| NFR-09 · Khôi phục | Phục hồi snapshot cô lập, nạp lại phần thiếu, tính từ lúc phát hiện lỗi | Khôi phục trong 30 phút (RTO), mất tối đa 5 phút dữ liệu (RPO), tổng và khóa khớp phần đã phục hồi | Giữ nhãn chưa sẵn sàng, ghi phần thiếu và xin quyết định về replay |
| NFR-10 · Quan sát | Cho upstream trả thiếu một vùng trong khi job báo thành công | Trong 5 phút có cảnh báo kèm run ID, vùng, kỳ bị ảnh hưởng và owner. Không lộ bản ghi gốc | Kiểm tra rule theo từng vùng và tuyến nhận cảnh báo |

## Ghi bằng chứng

Ghi ID, tải, lần lặp, bản code, dữ liệu đầu vào, cách gây lỗi, trạng thái người đọc và checkpoint trước/sau, số đo và liên kết artifact. Đo p95 theo cách đã thống nhất, ví dụ lấy giá trị thứ 19 khi xếp 20 lần tăng dần. Ghi riêng lần timeout. Không loại lần lỗi để làm đẹp số.

**Quyết định mẫu** · 20 lần đều dưới 12 phút nhưng một lần quét 8 GiB. NFR-02 là FAIL vì có trần theo từng lần. Nếu chưa có thống kê bytes thì ghi NOT_RUN cho phần chi phí và tách nó thành tiêu chí riêng trước khi kết luận.
