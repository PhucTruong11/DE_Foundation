# Viết code vừa đủ và kiểm chứng theo mục tiêu

Áp dụng có chọn lọc cách đơn giản hóa của Ponytail 5.4.0 và cách lập kế hoạch, TDD, điều tra lỗi, xác minh của Superpowers (bản tham khảo 0722921d). Dùng được khi agent chỉ đọc Markdown. Đây là quy ước DE cá nhân, không bật plugin toàn máy.

## Chọn cách làm

| Loại việc | Trước khi sửa | Dừng khi |
|---|---|---|
| Tài liệu, cấu hình nhỏ | Đọc người dùng trực tiếp và vị trí tác động | Ví dụ hoặc cấu hình được kiểm tra, diff không lan rộng |
| Bug | Tái hiện đầu vào lỗi, lần theo caller tới bước đầu tiên sai | Test đỏ vì đúng lỗi, xanh sau sửa, ca hợp lệ cũ còn đúng |
| Hành vi mới | Lấy ví dụ tính tay, hợp đồng, ranh giới đọc/ghi, AC | Mỗi AC bắt buộc có bằng chứng hoặc nêu rõ chặn |
| Refactor | Đóng băng output và lỗi mong đợi trên fixture trước | Không đổi grain, giá trị, thứ tự cần thiết, lỗi và tác dụng phụ |
| Tối ưu | Đo bản gốc và cô lập nút thắt | [Đạt mục tiêu và bảo toàn đúng đắn](../skills/de-performance/SKILL.md) |

## Ponytail trong code DE

1. Kiểm tra code hiện hữu đã làm được chưa. Lần theo cả nơi gọi, schema, fixtures, kiểm tra, tài liệu và consumer. Sửa tại chỗ định nghĩa hành vi, tránh thêm một lớp chuyển tiếp chỉ để thay tên.
2. Ưu tiên mẫu chung của dự án, tiếp theo là nền tảng và thư viện chuẩn, rồi dependency đã khóa. Nếu cần gói mới, ghi phần không thể đáp ứng, chi phí triển khai, rủi ro và test tương thích.
3. Giữ luồng thẳng, đặt tên theo grain và đơn vị như `net_vnd`, `event_at_utc`. Tách hàm nếu có một quy tắc có thể kiểm thử riêng. Tránh lớp cơ sở và cấu hình dự phòng khi chưa có trường hợp dùng.
4. Giữ nguyên kiểm tra đầu vào, quyền, timeout, xử lý lỗi, audit và rollback. Không rút gọn bằng bắt mọi lỗi rồi trả rỗng, bỏ validation, mất precision hoặc xóa logging sự cố. Mã ngắn vẫn phải giải thích được khóa và biên ngày.
5. Khi phải chấp nhận giới hạn, ghi ở nơi phát sinh kèm điều kiện thay thế. Ví dụ phép so CSV nạp vào RAM chỉ dành cho fixture nhỏ. Với bảng thật, chọn đối soát có lọc phân vùng.

## Superpowers trong một bước triển khai

1. **Khám phá** · Chốt điều cần đúng và điều không được đổi. Nếu hai cách hiểu cho hai KPI khác nhau, tính cả hai trên một mẫu rồi xin quyết định về phần còn mơ hồ. Không chặn phần đã rõ.
2. **Lập kế hoạch** · Mỗi bước có AC, đường dẫn, test, dữ liệu vào, kỳ vọng, giới hạn và điều kiện hoàn tác. Dùng [mẫu](../templates/goal-plan.md) khi có nhiều bước.
3. **Đỏ** · Thêm một test hành vi nhỏ. Chạy và đọc lỗi. Lỗi import, sai đường dẫn hoặc dịch vụ không khả dụng không chứng minh đã tái hiện lỗi nghiệp vụ.
4. **Xanh** · Thay đổi nhỏ nhất giải quyết ca lỗi cho cả phạm vi. Chạy lại test mục tiêu, ca biên, rồi tập hồi quy liên quan. Nếu phải đổi đáp án chuẩn, chỉ ra quyết định nghiệp vụ thay đổi và ai xác nhận.
5. **Dọn** · Bỏ trùng, kiểm tra caller và chạy lại. So diff với kế hoạch. Không gộp format toàn repo và thay đổi hành vi. Không tự commit chỉ vì một bước đã xanh.
6. **Xác minh** · Chạy lệnh mới trên đúng phiên bản. Đọc mã thoát, số test chạy/bỏ qua, đầu ra thực và thay đổi ngoài ý muốn. Phân biệt code sẵn sàng review với dữ liệu đã sẵn sàng sử dụng.

## Khi sửa mãi vẫn lỗi

Giữ input và phiên bản cố định. Viết một giả thuyết có thể bác bỏ. Quan sát từng ranh giới nguồn → chuẩn hóa → join → tổng hợp → publish và tìm điểm đầu tiên sai. Thay một biến mỗi lần. Nếu nhiều lần thử không tạo bằng chứng mới, quay lại hợp đồng, ví dụ tối thiểu và giả định hệ thống. Không tăng retry cho lỗi logic.

**Ví dụ** · Nhiều dòng sau join có thể do hai phiên bản dimension cùng hiệu lực. Đếm số bản khớp trên từng khóa fact và kiểm tra khoảng hiệu lực. Chốt quy tắc xử lý chồng lấn trước khi sửa. Thêm `DISTINCT` cuối truy vấn có thể che nhân bản hoặc gộp giao dịch hợp lệ.
