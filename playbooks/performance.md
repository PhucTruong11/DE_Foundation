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

## Khi replay hoặc audit chậm

- Đếm số phản hồi, số lần xác minh, số byte đọc và số partition giải mã. Nếu cùng body được kiểm nhiều lần, thử tái sử dụng trong một lượt với giới hạn bộ nhớ và kiểm lại khi vượt giới hạn. Lập chỉ mục theo nguồn và khóa tra cứu khi chi phí duyệt lặp đã đáng kể.
- Với cache audit, ghi rõ điều kiện hợp lệ gồm danh sách partition, định danh nội dung, phiên bản schema, quy tắc kiểm tra và cách chuẩn hóa hash. Đổi một điều kiện phải dẫn tới kiểm lại phần bị ảnh hưởng. Thiếu bằng chứng hoặc cache lỗi thì quay về full audit. Giữ đường kiểm độc lập bỏ qua cache.
- Đổi metadata có thể giữ giá trị nghiệp vụ. Chỉ tái sử dụng kết quả khi kiểm chứng được cả khóa và dữ liệu thuộc phép kiểm đó. Hash ghép từ từng ngày có thể khác SHA-256 trên toàn bộ dòng theo khóa. Giữ thứ tự và precision của hợp đồng cũ, kiểm cả thay đổi ngoài luồng.
- Đọc từng partition hoặc batch nếu RAM tăng theo lịch sử. Đo thêm I/O và dung lượng tạm khi sort trên đĩa. Ghi đúng phạm vi đo bộ nhớ, chẳng hạn heap Python, RSS hoặc đỉnh container. Phân biệt giảm parse với giảm byte đọc.

## Khi DAG có nhiều task

1. Vẽ đường phụ thuộc chậm nhất. Đo thời gian thực của cả DAG, khoảng từ model đầu bắt đầu tới model cuối kết thúc và thời gian xử lý do engine báo. Tổng thời gian task đang chạy song song có thể lớn hơn thời gian thực. Không gán toàn bộ chênh lệch cho khởi động container.
2. So tuần tự → song song giữ graph → song song thêm cache. Khi muốn đo riêng cache, dùng cùng cách khởi tạo schema, policy, dữ liệu và kiểm tra retry. Tách bản gom theo tầng vì thay đổi phạm vi quan sát và chạy lại. Ghi số lần thử, số task phải chạy lại khi một model lỗi và chi phí giữ khóa lúc publish.
3. Với cache parse, khóa theo đầu vào tương thích, cấu hình, phiên bản và đích. Dùng bản sao riêng cho mỗi lần thử. Kiểm thay đổi, hỏng và thiếu file. Nếu có thể bỏ cache thì parse lại. Phân biệt sao chép thành công với engine thực sự dùng lại cache qua log hoặc chỉ số riêng.
4. Báo riêng số dòng đọc, ghi, bộ nhớ đỉnh và chi phí đối soát ở từng tầng. Một truy vấn trả vài dòng vẫn có thể quét lịch sử. Một lần replay bỏ ghi event vẫn có thể thay toàn bộ bảng tổng hợp. Dùng [bảng đo](../templates/benchmark.md) riêng cho thử nghiệm cô lập và quan sát sau deploy.

## Ví dụ quyết định trên số liệu giả lập

Chọn p95 theo hạng làm tròn lên. Với 20 lần hoàn tất, dùng giá trị thứ 19 sau khi xếp tăng dần. Báo cả số lần timeout và quy tắc xử lý đã chốt. Chạy xen kẽ bản gốc/mới với cùng điều kiện, không trộn cache nóng và lạnh.

- Gốc 12 phút, mới 8 phút. Giảm 4 phút, tương đương 33,3% theo `(12−8)/12`. Nếu gốc bằng 0, chỉ báo chênh lệch tuyệt đối.
- Bản mới bỏ mất 2 đơn đã sửa sau 48 giờ dù tổng số đơn không đổi. Loại bản mới. Thử chọn khóa theo thời gian cập nhật rồi xây lại cả ngày cũ lẫn mới.
- Nếu tổng đúng nhưng chi phí quét vượt giới hạn, ghi FAIL cho chi phí. Nếu chưa đo trên hạ tầng đích, ghi NOT_RUN cho mục tiêu này.

Ghi kết quả vào [bảng đo](../templates/benchmark.md). Chỉ kết luận trong phạm vi dữ liệu và cấu hình đã đo.
