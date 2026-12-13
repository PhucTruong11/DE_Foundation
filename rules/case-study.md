# Tiêu chuẩn case study DE

Một case tốt cho phép dev khác tái hiện và người dùng hiểu nên làm gì. Chọn một quyết định có đánh đổi. Ghi rõ điều gì chỉ là giả định, điều gì đã đo và dữ liệu nào chưa đủ.

## Tự chấm trước khi đưa vào portfolio

Mỗi hàng 0 nếu thiếu, 1 nếu mới mô tả, 2 nếu có bằng chứng kiểm tra được. Đánh dấu N/A kèm lý do cho phần thật sự ngoài phạm vi và loại khỏi mẫu số. Điểm dùng để chọn chỗ cần cải thiện, không thay thế quyết định review.

| Tiêu chí | Bằng chứng để đạt 2 |
|---|---|
| Business | Người quyết định, hạn, hành động, chi phí dương giả/âm giả và nguồn kiểm tra lại |
| Hợp đồng | Grain, khóa, event/ingestion, đơn vị, trạng thái, nguồn chuẩn và ngoại lệ được minh họa |
| Kiến trúc | Hai lựa chọn, lý do chọn, chi phí vận hành, điểm hỏng và cách khôi phục |
| Độ đúng | Kỳ vọng tính tay độc lập, khóa và tổng theo nhóm, ca kiểm tra có thể đỏ |
| Độ tin cậy | Replay, đến muộn hoặc lỗi phù hợp và đầu ra trước/sau quan sát được |
| Hiệu năng | Khối lượng, điều kiện đo, giới hạn tài nguyên và so sánh có thể chạy lại |
| Insight | Quan sát có mẫu số, giả thuyết cạnh tranh, phép bác bỏ, hành động và theo dõi |
| Bàn giao | Từ môi trường sạch có thể tìm input, lệnh, kết quả, giới hạn và lịch sử quyết định |

**Điều kiện chặn** · Có dữ liệu nhạy cảm chưa xử lý, bịa kết quả đo, không tái hiện được phát biểu chính, hoặc lẫn dữ liệu tương lai trong phân tích tại một thời điểm thì chưa công bố kết luận. Một thiết kế chưa chạy vẫn có thể trình bày nếu ghi rõ là đề xuất.

## Câu hỏi tự bảo vệ

- Nếu nguồn đến muộn 6 giờ thì ai ra quyết định sai, hệ thống hiển thị trạng thái gì và bản nào được sửa?
- Nếu tổng và số dòng không đổi, một lỗi nào vẫn có thể làm sai quyết định?
- Khi dữ liệu tăng 10 lần, bước nào có khả năng chạm giới hạn đầu tiên? Dựa vào số đo hay chỉ là giả thuyết?
- Nếu chỉ giữ một bảng, một kiểm tra và một biểu đồ, bạn giữ gì và mất khả năng trả lời câu hỏi nào?
- Nếu bỏ phần AI sinh, bạn có thể giải thích đường đi của một bản ghi và chứng minh kết quả bằng tay không?
