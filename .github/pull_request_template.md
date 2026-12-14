## Quyết định và phạm vi

- Liên kết issue / Spec, phiên bản, người chốt, mức rủi ro, điều gì thay đổi với người dùng?
- Nguồn → đích, grain, khóa, múi giờ, cửa sổ [từ, đến), phạm vi ghi và phần giữ nguyên.
- AI đã hỗ trợ phần nào? Người thực hiện đã tự kiểm tra giả định nào? File và dòng rủi ro nhất?
- Mục tiêu ban đầu, thay đổi so với plan và phần không làm. Nếu tối ưu, ghi baseline, tải, cache, số lần đo, kết quả và điều kiện loại.

## Bằng chứng tại phiên bản được review

Ghi SHA, môi trường, snapshot, lệnh tái hiện và nguồn kỳ vọng độc lập. Mỗi tiêu chí một dòng. Chỉ dùng PASS, FAIL, NOT_RUN. Che dữ liệu nhạy cảm.

| ID | Đầu vào | Kỳ vọng | Thực tế | Trạng thái | Link lần chạy hoặc artifact và lý do chưa chạy |
|---|---|---|---|---|---|
| AC-01 | | | | NOT_RUN | |

- Đối soát số dòng, khóa thiếu/thừa/trùng, tổng theo nhóm, chênh lệch và nguyên nhân.
- Ca phản chứng nào khiến kiểm tra thất bại? Khi chạy lại hoặc lỗi giữa chừng, người đọc thấy gì?
- NFR, chi phí, quyền truy cập, rủi ro tồn dư và người xử lý phần chưa chạy.
- Nếu có replay hoặc backfill, ghi ca đã kiểm theo [checklist pipeline](../templates/dev-review.md#checklist-pipeline), số ghi thực và checkpoint trước/sau. Khi tối ưu, điền [bảng đo](../templates/benchmark.md) ngay trong PR, gồm cả trường hợp chậm hơn.

## Phát hành và phục hồi

- Môi trường, thứ tự phát hành, chỉ số cần theo dõi, ngưỡng dừng, người trực.
- Cách phục hồi code, dữ liệu, checkpoint và kiểm tra lại đầu ra phụ thuộc.
- Reviewer ghi quyết định trên đúng phiên bản, giải thích tiêu chí còn chặn merge hoặc phát hành.
- Dev tự chọn một giao dịch, tính tay và ghi ca phản chứng đã chạy. Sau khi sửa ghi phiên bản kiểm tra lại và kết quả.
