# Công cụ DE Foundation

Tại kho nguồn, `tools/adopt.py` mặc định nối hoặc tạo `AGENTS.md` cho dự án mới để đọc hướng dẫn chung. Xem `ADOPTION.md` ở gốc DE_Foundation để chọn thêm agent hoặc xuất bản sao bằng `--mode copy`. Bản xuất chỉ có công cụ đối soát bên dưới.

## Đối soát CSV theo khóa

Dùng [reconcile.py](reconcile.py) cho hai trích xuất nhỏ cùng cửa sổ, cùng grain và đơn vị. Công cụ chỉ đọc, dùng Python 3.10+ và nạp cả hai tệp vào bộ nhớ. Tính bộ chuẩn độc lập từ Spec, sổ kiểm soát hoặc fixture tính tay.

```powershell
python tools/reconcile.py examples/retail/expected.csv examples/retail/wrong.csv --key day channel --value net_vnd
```

- `--key` nhận một hoặc nhiều tên cột. Mỗi tổ hợp phải duy nhất, không rỗng. Khóa được so nguyên văn, giữ số 0 đầu và khoảng trắng.
- `--value` nhận một cột số nguyên có thể âm, ví dụ VND, cents hoặc số lượng. Dùng đơn vị nhỏ nhất đã chốt. Không trộn tiền tệ. Tách từng loại tiền trước khi lấy tổng.
- Đầu vào CSV UTF-8, phân cách bằng dấu phẩy, có header. Cột ngoài danh sách không tham gia so sánh giá trị. Công cụ không tự lọc ngày hoặc kiểm tra đúng múi giờ.
- Mã `0` là PASS theo khóa và giá trị đã chọn. Mã `1` là FAIL khi thiếu khóa (missing), thừa khóa (extra) hoặc khác giá trị trên khóa chung (changed). Mã `2` là lỗi đầu vào, chưa đủ bằng chứng. Xem `$LASTEXITCODE` ngay sau lệnh trong PowerShell.
- Không in giá trị khóa ra console. Tổng cũng có thể nhạy cảm, chỉ chia sẻ khi được phép. Nếu cần định vị sai lệch, so hai tệp theo khóa trong môi trường được phép.
- Hai tệp cùng nội dung không chứng minh nguồn độc lập. Tệp rỗng cần xác nhận nguồn hoàn tất theo chính sách riêng. Công cụ không chứng minh hiệu năng, replay, transaction hay tính đúng của quá trình sinh CSV.
