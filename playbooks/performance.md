# Tối ưu theo bằng chứng

Chốt một mục tiêu có giá trị với người dùng, chẳng hạn báo cáo sẵn sàng trước giờ họp. Đo riêng thời gian chờ nguồn, đợi tài nguyên, thực thi, audit và publish. Nếu nguồn tới lúc 08:10, giảm truy vấn từ 5 phút còn 1 phút không đủ để đạt SLA 08:00.

| Dấu hiệu | Đo để phân biệt | Thay đổi nhỏ để thử | Điều dễ làm sai |
|---|---|---|---|
| API chậm | Trang, kích thước, latency, retry, mã giới hạn | Giảm cột và khoảng lấy, giữ cursor | Tăng song song gây lặp hoặc bỏ trang |
| Python tăng RAM | Bộ nhớ đỉnh theo batch, số khóa đang giữ | Luồng đọc có giới hạn và flush từng batch | Dedup riêng từng chunk bỏ sót trùng xuyên chunk |
| SQL quét lớn | Partition thực đọc, byte quét và dòng qua từng bước | Đẩy predicate có cùng nghĩa xuống nguồn | Lọc ngày sự kiện làm rơi bản cập nhật muộn |
| Join phình | Số dòng trước/sau và phân bố số bản khớp | Chốt bản dimension có hiệu lực, giảm cột | Chọn bản mới nhất làm sai lịch sử |
| dbt incremental chậm | Phạm vi model, vùng bị ghi lại, late distribution | Chỉ xử lý khóa và kỳ thay đổi có căn cứ | Bỏ sót ngày cũ khi bản sửa đổi ngày |
| Worker mất cân bằng | Thời lượng task và kích thước từng nhóm | Thử phân phối lại theo khóa phù hợp | Mất thứ tự cần thiết cho window hoặc CDC |
| DAG chờ lâu | Tách queue time, execution time và pool | Giảm công việc dư và phụ thuộc không cần | Thay giới hạn dùng chung ảnh hưởng dự án khác |

## Ví dụ quyết định trên số liệu giả lập

Chọn p95 theo hạng làm tròn lên. Với 20 lần hoàn tất, dùng giá trị thứ 19 sau khi xếp tăng dần. Báo cả số lần timeout và quy tắc xử lý đã chốt. Chạy xen kẽ bản gốc/mới với cùng điều kiện, không trộn cache nóng và lạnh.

- Gốc 12 phút, mới 8 phút. Giảm 4 phút, tương đương 33,3% theo `(12−8)/12`. Nếu gốc bằng 0, chỉ báo chênh lệch tuyệt đối.
- Bản mới bỏ mất 2 đơn đã sửa sau 48 giờ dù tổng số đơn không đổi. Loại bản mới. Thử chọn khóa theo thời gian cập nhật rồi xây lại cả ngày cũ lẫn mới.
- Nếu tổng đúng nhưng chi phí quét vượt giới hạn, ghi FAIL cho chi phí. Nếu chưa đo trên hạ tầng đích, ghi NOT_RUN cho mục tiêu này.

Ghi kết quả vào [bảng đo](../templates/benchmark.md). Chỉ kết luận trong phạm vi dữ liệu và cấu hình đã đo.
