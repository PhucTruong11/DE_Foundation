# Spec — <tên thay đổi> · v<phiên bản>

Trạng thái DRAFT / APPROVED / SUPERSEDED · Người chốt nghiệp vụ <…> · Lead <…> · Ngày và liên kết quyết định <…>

## 1. Quyết định cần hỗ trợ

- Ai dùng, vào lúc nào, để chọn hành động nào? Nếu trễ hoặc sai thì thiệt hại gì?
- Chỉ số và công thức, tử số, mẫu số, tập đủ điều kiện, đơn vị, quy tắc làm tròn, mẫu số 0.
- Hiện trạng → mong muốn. Một ví dụ được tính, một ví dụ bị loại và lý do.
- Ngoài phạm vi <…>. Câu hỏi chưa chốt, hai kết quả có thể khác nhau, người trả lời <…>.

## 2. Hợp đồng dữ liệu

| Mục | Quyết định và ví dụ |
|---|---|
| Nguồn chuẩn → bảng đích → người dùng | <schema, cột bắt buộc, độ nhạy, owner> |
| Grain và khóa | <một dòng là gì ở mỗi bước, khóa join, 1:N, null, trùng cùng phiên bản> |
| Thời gian | <event, ingestion, múi giờ, khoảng [từ, đến), giờ chốt, as-of> |
| Chỉnh sửa | <phiên bản thắng, hoàn/hủy/xóa, đến muộn trong và ngoài lookback> |
| Độ đầy đủ | <dấu hiệu nguồn đã xong, rỗng hợp lệ, nguồn thiếu, schema thay đổi> |
| Ghi và đọc | <append/upsert/replace, phân vùng, khóa writer, watermark, người đọc thấy gì khi lỗi> |

## 3. Kế hoạch và ranh giới

- Stack, phiên bản theo lock, quy ước và đường dẫn mẫu <…>.
- Từng bước <mã AC → file hoặc model → thuật toán → lệnh test hoàn chỉnh → kết quả dự kiến>.
- Tự làm trong phạm vi <…>. Việc cần quyền riêng, môi trường và cửa sổ <…>. Không đụng tới <…>.
- Cách triển khai thử, ngưỡng dừng, báo động cho ai, cách phục hồi dữ liệu và trạng thái <…>.

## 4. Tiêu chí trước khi triển khai

| ID | Bắt buộc ở bước nào | Input / lỗi mô phỏng | Kỳ vọng tính độc lập và cách tính | Cách kiểm |
|---|---|---|---|---|
| AC-01 | PR | <ca chuẩn> | <khóa, giá trị cụ thể> | <lệnh> |
| AC-02 | PR | <ca biên làm đổi quyết định> | <kết quả> | <lệnh> |
| AC-03 | PR | <chạy lại hoặc lỗi giữa chừng> | <trạng thái trước/sau> | <lệnh> |
| NFR-01 | <PR/staging> | <tải, khoảng đo> | <ngưỡng và đơn vị> | <chỉ báo, lệnh> |

Chọn các dòng phù hợp, thêm tiêu chí còn thiếu. Lưu nguồn tính kỳ vọng, tránh lấy output làm đáp án. Khi thay đổi định nghĩa, ghi phiên bản cũ, lý do, người chốt và tiêu chí cần chạy lại. Điền thực tế vào [mẫu PR](../.github/pull_request_template.md).
