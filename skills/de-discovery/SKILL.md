---
name: de-discovery
description: Làm rõ câu hỏi kinh doanh, KPI mơ hồ và ngoại lệ theo domain để soạn Spec dữ liệu có ví dụ tính tay. Dùng khi nhận yêu cầu dashboard, pipeline hoặc thay đổi định nghĩa chỉ số.
---

Chọn [case theo domain](../../domains/README.md) hoặc [khung phỏng vấn](../../playbooks/business.md) theo ngành liên quan. Nếu ngành mới, bắt đầu từ vòng đời một đối tượng. Tìm quyết định, người dùng, hạn chót và nguồn đối chiếu trong tài liệu được phép đọc trước khi hỏi.

1. Chọn một từ dễ hiểu sai như “đã giao”. Đưa ra hai cách hiểu và một ví dụ nhỏ khiến kết quả khác nhau. Ưu tiên câu hỏi làm đổi hành động.
2. Ghi nguồn sự kiện, grain, khóa, trạng thái, thời điểm xảy ra và thời điểm hệ thống biết. Nêu cách phát hiện thiếu nguồn và cách đối soát.
3. Trả về quan sát có căn cứ, giả thuyết thay thế và phép kiểm tra phân biệt. Chỉ gắn nhãn đã xác nhận cho quyết định có căn cứ.
4. Nếu cần Spec, điền [mẫu](../../templates/spec.md) theo mức rủi ro. Mỗi tiêu chí có input, kết quả tính trước và cách bác bỏ. Ghi rõ người cần chốt điểm còn mở. Không tự đánh dấu phê duyệt.

5. Chốt quan hệ 0/1/n giữa hai phía trước join, kỳ báo cáo và cách giữ khóa không khớp. Không suy chính sách thiếu dữ liệu từ mẫu.
6. Khi router hoặc Doctor gợi ý nhiều ngành, chọn mục theo quyết định cần hỗ trợ. Ví dụ bỏ giỏ lấy [shopping](../../domains/cases.md#shopping), còn doanh thu nhóm đơn lấy [ecommerce](../../domains/cases.md#ecommerce). Dùng một phản ví dụ để chốt grain trước khi đọc thêm mục khác.
