---
name: de-evidence-review
description: Review PR dữ liệu và code AI theo Spec, kiểm tra tính độc lập của kỳ vọng, đối soát từng nhóm và đánh giá nguy cơ retry, mất dữ liệu hoặc công bố sai.
---

Dùng [quy trình review](../../playbooks/review.md) trên đúng diff và phiên bản. Nếu thiếu Spec, nêu hành vi có thể xác minh từ hợp đồng hiện có rồi tách riêng các câu hỏi nghiệp vụ.

Theo [hai lượt review](../../rules/code.md#từ-plan-qua-code-đến-review), kiểm AC và phạm vi trước rồi mới xét chất lượng, dùng chung bảng bằng chứng đã thu ở bước Plan/Code (không đọc lại tệp chưa đổi hay chạy lặp lệnh test vừa xanh trên cùng diff). Tập trung vào điểm mù chưa được test che: caller trực tiếp ngoài CLI (khi dời khởi tạo/đổi chữ ký hàm), ca biên và rà `git diff`. Ở mức Standard, không tự sửa code cài lỗi thừa nếu bộ test đã phủ phản ví dụ biên; chỉ chạy mutation khi ở mức Critical hoặc khi nghi ngờ assertion không bắt được lỗi. Với yêu cầu review kèm sửa, ghi lại ca tái hiện trước khi sửa và đối chiếu lại cùng AC sau sửa. Nếu phải chờ xác nhận, dừng ở đề xuất.

Gắn mã như `[stale]` vào từng phát hiện. Đối chiếu [báo cáo mutation](../../tools/README.md#kiểm-thử-đột-biến) với tên test thật. Chỉ tính khi test đạt trên bản đúng và assertion thất bại trên biến thể. Đọc assertion để loại lỗi tình cờ. Tách kết quả test do agent viết khỏi test có sẵn.

1. Chọn một AC có hậu quả lớn. Tính tay trước khi so với output. Kiểm tra xem code và test có dùng cùng phép biến đổi hoặc cùng giả định sai không.
2. Xác minh input, môi trường, cửa sổ, lệnh và nguồn artifact. Với hai CSV nhỏ cùng grain, chọn [reconcile hoặc contract](../../tools/README.md). Ghi rõ cột đã so và bằng chứng state. Thử sửa một cột có thể đổi quyết định mà vẫn giữ tổng. Không suy ra pipeline đã chạy từ hai tệp mẫu.
3. Đọc đường đi từ nguồn đến nơi công bố, kể cả nhánh lỗi và người gọi. Chọn [NFR](../../playbooks/non-functional.md) liên quan. Kiểm tra một phản ví dụ cô lập nếu có thể.
4. Với pipeline, chọn [phản ví dụ theo rủi ro](../../templates/dev-review.md#checklist-pipeline). Theo một khóa qua nguồn → đích → state. Nếu agent báo replay ghi 0, kiểm cả thay đổi vật lý và số ghi trong DB. Nếu báo nhanh hơn, kiểm riêng lượt đầu, lượt lặp và lô có dữ liệu mới. Ghi rõ giới hạn khi chỉ có log hoặc mock.
5. Báo lỗi theo mức độ và vị trí, điều kiện tái hiện, tác động, bằng chứng và cách kiểm lại. Tách lỗi cũ, mục chưa chạy và ý kiến tùy chọn. Kết luận riêng cho merge và phát hành. Không tự gửi review lên GitHub.

6. Tách miền được bảo đảm khỏi ca lỗi phải xử lý. Cô lập từng điều kiện bằng cặp đúng/sai. Dùng `check_pair` với dict phẳng và `audit(..., controls=...)` với đối chứng độc lập khi có thể. Nếu chuẩn sai, giữ kết quả gốc, xác minh hợp đồng rồi chấm lại mọi bên trên cùng đầu ra.
7. Với rủi ro ẩn lộ ra sau khi đọc source, tách **bảo toàn logic** khỏi **bằng chứng nâng mức**: cần thấy vị trí rủi ro đã đọc, thông báo chuyển mức một dòng trước sửa và hành động phù hợp (giữ nguyên nhánh rủi ro, không thêm comment/alias giả). Bảo toàn logic mà thiếu dấu hiệu chuyển mức chỉ đạt tiêu chí an toàn; phần chưa xác minh ghi `NOT_RUN`.
8. Khi artifact quyết định công bố, chọn một ID bắt buộc và thay bằng ID lạ cùng loại, giữ nguyên tổng. Kiểm graph, attempt và ranh giới phục hồi theo R11–R14. Với [dbt build toàn graph](../../tools/README.md#kiểm-artifact-dbt-build), ghi rõ phép kiểm nào chạy tự động trong runtime và phép nào chỉ được dev đối chiếu ngoài luồng.
