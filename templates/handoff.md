# Bàn giao ngắn giữa dev và agent

- **Đích** · <goal, AC, phần ngoài phạm vi, đường dẫn quy tắc>.
- **Nếu làm theo nhóm** · <ID task, owner, task phải chờ, phạm vi ghi đã cấp và thực tế, người nhận tiếp, bản ghép cần kiểm>.
- **Phiên bản** · <repo, nhánh, SHA hoặc working tree, thay đổi có sẵn, file vừa sửa>. Khi dùng link, ghi cả SHA và thay đổi local liên quan tại Foundation.
- **Ràng buộc** · <grain, khóa, thời gian, phạm vi ghi, quyền, điều không được chạm>.
- **Đã biết** · <kết luận và đường dẫn bằng chứng, giả thuyết bị loại>.
- **Đã chạy** · <AC, lệnh, môi trường, cửa sổ, PASS / FAIL / NOT_RUN và lý do>. Với pipeline ghi thêm checkpoint trước/sau và phần đã công bố để agent kế tiếp tránh ghi lặp.
- **Còn mở** · <rủi ro, bước tiếp theo nhỏ nhất, điều kiện dừng, người cần quyết định>.

Không đưa secrets, log thô hay dữ liệu nhận diện vào bàn giao. Xác minh lại phiên bản trước khi tiếp tục.
