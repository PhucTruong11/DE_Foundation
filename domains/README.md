# Từ domain đến insight có thể kiểm chứng

Bắt đầu với người ra quyết định. Sau đó chọn một trường hợp có thể khiến họ hành động sai. Dữ liệu dưới đây đều giả lập, không mô tả trạng thái thực của dự án hay thị trường.

| Domain | Quyết định cần hỗ trợ | Lỗi cần phân biệt |
|---|---|---|
| [Hành vi và funnel](product.md) | Có ưu tiên sửa luồng checkout hay tìm kiếm? | Reach khác conversion theo thứ tự. Tìm kiếm không có click chưa chắc không có kết quả |
| [Crypto đa sàn](market.md) | Có đưa kỳ dữ liệu vào báo cáo so sánh? | Chưa đóng nến, thiếu nến, zero-volume, khác công cụ |
| [DeFi](defi.md) | Có cần điều tra dòng vốn rút ra? | Biến động giá, số lượng, thay đổi phạm vi và bản sửa lịch sử |
| [Bán lẻ](../examples/retail/README.md) | Kênh nào cần đối soát hoàn tiền? | Kênh bán khác kênh xử lý, tổng đúng nhưng nhóm sai |
| [Thanh toán, logistics, SaaS, tồn kho, sản xuất và bán lẻ](../playbooks/business.md) | Người phụ trách cần hành động khi nào? | Thời hạn, mẫu số, vòng đời, đơn vị và dữ liệu đến muộn |

## Cách làm một domain mới trong một buổi

1. Hỏi người vận hành kể lại một lần xử lý thật. Vẽ dòng đời của một đối tượng cùng nơi phát sinh sự kiện và nơi sửa lỗi.
2. Xin một tình huống đúng, một ngoại lệ và báo cáo dùng để chốt. Viết hai định nghĩa KPI dễ bị lẫn rồi tính thử trên cùng một mẫu.
3. Chỉ định nguồn chuẩn, độ trễ, cách nhận biết thiếu dữ liệu và tiêu chí dừng công bố. Xác nhận ai có quyền thay đổi lịch sử.
4. Chia theo nhóm hành động được. Kiểm tra thay đổi tracking, độ phủ và cơ cấu mẫu trước khi quy kết nguyên nhân.
5. Hoàn thiện [case](../templates/case-study.md), tự chấm bằng [rubric](../rules/case-study.md). Tách kết quả thực nghiệm khỏi giả định chưa kiểm tra.
