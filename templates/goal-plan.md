# Goal · <kết quả người dùng cần>

- Người dùng và quyết định <…>. Baseline, nguồn số đo, mục tiêu và hạn <…>.
- Bất biến <grain, dữ liệu không được đổi, giới hạn tài nguyên>. Ngoài phạm vi <…>.
- Spec/phiên bản và người chốt <…>. Giả định có thể bác bỏ <…>. Môi trường, cửa sổ và quyền được giao <…>.

| Bước / AC | Phụ thuộc, file, thay đổi tối thiểu | Input → kỳ vọng và lệnh kiểm | Điều kiện dừng / phục hồi | Thực tế và bằng chứng |
|---|---|---|---|---|
| 1 | Đóng băng hiện trạng | <lệnh, dữ liệu, lỗi cần tái hiện> | <thiếu baseline> | NOT_RUN |
| 2 | Sửa nguyên nhân | <test mục tiêu, ca biên> | <sai bất biến> | NOT_RUN |
| 3 | Hồi quy và bàn giao | <test, đối soát, benchmark nếu cần> | <không đạt ngưỡng> | NOT_RUN |

Khi đổi kế hoạch, ghi ngày, bằng chứng mới, bước bị tác động và cách kiểm lại. Sau cùng ghi điều kiện merge, điều kiện phát hành và phần cần người quyết định.
