# Phiếu review của dev · <PR hoặc working tree>

**Kết luận đề xuất** · <chặn / cần làm rõ / đủ điều kiện merge>. **Phát hành** · <đủ / chưa đủ và lý do>. Người duyệt và phiên bản đã xem <…>.

## Điều phải đúng

- Người dùng, thay đổi dự kiến và một điều không được đổi <…>.
- Base → head, file có rủi ro, thay đổi chưa commit, môi trường kiểm tra <…>.
- Tự tính trên một mẫu trước khi xem expected của agent <…>.

| Mức | File và dòng / AC | Input gây lỗi → thực tế so với kỳ vọng | Ảnh hưởng và điều kiện sửa xong |
|---|---|---|---|
| <chặn, cần làm rõ, gợi ý> | | | |

Nếu không có lỗi xác nhận được, bỏ bảng trống. Nêu riêng các giả thuyết chưa kiểm chứng.

## Bằng chứng dev tự kiểm tra

- Lệnh, mã thoát, phiên bản, nguồn dữ liệu, cửa sổ <…>. Ca nào cố ý sai và test có đỏ không?
- Khóa thêm/mất/trùng, tổng theo nhóm, vùng ngoài phạm vi <…>.
- Khi ghi dở, retry hoặc dữ liệu muộn, người đọc và checkpoint thấy gì <…>?
- PASS / FAIL / NOT_RUN theo AC, lý do, người đảm trách phần còn thiếu, điều kiện phát hành và phục hồi <…>.

Sau sửa, kiểm lại cùng phản ví dụ trên SHA mới, đọc phần diff phát sinh, đánh dấu nhận xét nào đã được giải quyết bằng bằng chứng.
