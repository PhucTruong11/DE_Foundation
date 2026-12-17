# Từ domain đến insight có thể kiểm chứng

Bắt đầu với người ra quyết định. Sau đó chọn một trường hợp có thể khiến họ hành động sai. Dữ liệu dưới đây đều giả lập, không mô tả trạng thái thực của dự án hay thị trường.

| Domain | Quyết định cần hỗ trợ | Lỗi cần phân biệt |
|---|---|---|
| [Healthcare · Lịch khám](cases.md#healthcare) | Đổi giờ nhắc hẹn hay sửa đồng bộ? | Hủy, đổi lịch, thiếu check-in và vắng thật |
| [E-commerce · Đơn và hoàn](cases.md#ecommerce) | Kênh bán nào cần kiểm tra? | Doanh thu nhóm đơn, dòng tiền theo ngày, join nhân bản |
| [Shopping · Giỏ hàng](cases.md#shopping) | Sửa checkout hay ánh xạ người dùng? | Bỏ giỏ, chưa đủ 24 giờ, đổi thiết bị |
| [Social · Nội dung](cases.md#social) | Mở rộng tệp người xem hay tăng tần suất? | Impression, reach và người tương tác duy nhất |
| [Education · Lớp học](cases.md#education) | Lớp nào cần hỗ trợ? | Chưa hết hạn, học lại và cấp lại chứng nhận |
| [Logistics · Giao hàng](cases.md#logistics) | Có nên đổi tuyến? | Đơn giao đủ và kiện giao đúng hạn |
| [Hospitality · Khách sạn](cases.md#hospitality) | Có nên mở thêm phòng? | Đêm lưu trú, ngày trả và phòng bảo trì |
| [SaaS · Thuê bao](cases.md#saas) | Giữ khách hay giữ doanh thu? | Tăng gói, hạ gói, khách rời và khách mới |
| [Payments · Giao dịch](cases.md#payments) | Có phát sinh thu tiền hai lần? | Thử lại, thu thành công, webhook lặp và hoàn |
| [Manufacturing · Sản xuất](cases.md#manufacturing) | Điều chỉnh công đoạn nào? | Đạt lần đầu, đạt sau sửa và số lượt kiểm |
| [Hành vi và funnel](product.md) | Có ưu tiên sửa luồng checkout hay tìm kiếm? | Reach khác conversion theo thứ tự. Tìm kiếm không có click chưa chắc không có kết quả |
| [Crypto đa sàn](market.md) | Có đưa kỳ dữ liệu vào báo cáo so sánh? | Chưa đóng nến, thiếu nến, zero-volume, khác công cụ |
| [DeFi](defi.md) | Có cần điều tra dòng vốn rút ra? | Biến động giá, số lượng, thay đổi phạm vi và bản sửa lịch sử |
| [Bán lẻ](../examples/retail/README.md) | Kênh nào cần đối soát hoàn tiền? | Kênh bán khác kênh xử lý, tổng đúng nhưng nhóm sai |

Xem thêm [bài phỏng vấn, gồm cả tồn kho](../playbooks/business.md) khi chưa chốt người ra quyết định hoặc chưa xác định nguồn chuẩn.

## Cách làm một domain mới trong một buổi

1. Hỏi người vận hành kể lại một lần xử lý thật. Vẽ dòng đời của một đối tượng cùng nơi phát sinh sự kiện và nơi sửa lỗi.
2. Xin một tình huống đúng, một ngoại lệ và báo cáo dùng để chốt. Viết hai định nghĩa KPI dễ bị lẫn rồi tính thử trên cùng một mẫu.
3. Chỉ định nguồn chuẩn, độ trễ, cách nhận biết thiếu dữ liệu và tiêu chí dừng công bố. Xác nhận ai có quyền thay đổi lịch sử.
4. Chia theo nhóm hành động được. Kiểm tra thay đổi tracking, độ phủ và cơ cấu mẫu trước khi quy kết nguyên nhân.
5. Hoàn thiện [case](../templates/case-study.md), tự chấm bằng [rubric](../rules/case-study.md). Tách kết quả thực nghiệm khỏi giả định chưa kiểm tra.
