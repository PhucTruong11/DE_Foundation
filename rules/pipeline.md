# Hợp đồng và kiểm tra theo đường dữ liệu

Dùng như danh sách chọn theo lớp thực sự thay đổi. Không suy diễn tên database, engine, múi giờ hay quyền từ một dự án từng làm.

| Lớp | Câu hỏi buộc phải trả lời khi có liên quan | Bằng chứng để dev kiểm |
|---|---|---|
| Source/API | Có cursor ổn định, snapshot nhất quán, giới hạn trang, dấu hiệu hoàn tất? | Trang đầu/cuối, trùng giữa trang, lỗi giữa trang, tổng theo nguồn |
| Raw | Giữ được phiên bản gốc để chạy lại? Chứa dữ liệu hạn chế nào? | Run ID, checksum, thời gian lấy, số dòng, quyền và thời hạn lưu |
| Bronze | Đơn vị, kiểu, UTC, trường bắt buộc được kiểm ở đâu? | Hợp lệ + bị loại khớp đầu vào theo quy tắc, ví dụ null và schema drift |
| Silver | Khóa nghiệp vụ, thứ tự thắng, bản sửa/xóa, tính hiệu lực dimension? | Trùng khóa, tie, delete, sự kiện muộn, join 0/1/N và bản ghi không khớp |
| Gold | Mẫu số, grain, tiền tệ, lịch nghiệp vụ, đại lượng có cộng được? | KPI tính tay theo lát cắt, tổng kiểm soát, mẫu số 0, biên ngày |
| Serving | Người đọc thấy gì khi một bảng lỗi hoặc dữ liệu chưa đủ? | Phiên bản theo bảng, smoke test consumer, bản tốt cuối và cách quay lại |

## Incremental, CDC và snapshot

- Tách `event_at` (ngày nghiệp vụ), `updated_at` hoặc sequence nguồn (thứ tự thay đổi), `ingested_at` (lúc biết). Chọn cursor theo bảo đảm của nguồn. Nếu nhiều bản cùng timestamp, dùng tie-breaker có thứ tự ổn định và kiểm tra phân trang bị cắt giữa nhóm. Chốt cách xử lý dữ liệu không có thứ tự đáng tin cậy.
- Ví dụ cursor thời gian với lookback L và mốc cố định H. Đọc lại `[W−L, H)` khi nguồn cho phép lọc theo thời gian cập nhật. Khử trùng theo phiên bản từng khóa trên cả phần giao và dữ liệu có sẵn. Chỉ lưu W mới khi nguồn đã xác nhận đủ và phiên bản đọc được. Không suy ra tính đầy đủ chỉ từ MAX(timestamp).
- Ghi nhận và xử lý riêng thay đổi ngoài lookback. Nếu một bản sửa dời ngày kinh doanh, kiểm tra cả phân vùng cũ và mới. Không để bản cũ quay lại sau tombstone. Nếu nguồn chỉ cung cấp snapshot, chỉ suy ra xóa khi snapshot được chứng minh hoàn tất.
- Trước publish, so tập khóa hai chiều, duplicate/null, số bản bị loại, tổng kiểm soát theo ngày × nhóm, min/max thời gian và vùng ngoài phạm vi. Với tỷ lệ, đối soát cả tử và mẫu. Ghi tolerance theo đơn vị đã chốt.
- Mô phỏng lỗi trước và sau publish, kể cả mất ACK khi dữ liệu đã hiện nhưng trạng thái chưa cập nhật. Xác định ID phiên bản, cách retry và ai được khôi phục. Không hứa atomic nhiều bảng nếu chỉ từng bảng có transaction.

## Từ Raw đến checkpoint

Áp dụng theo hợp đồng của nguồn. Với luồng không có Raw, dùng thông tin định danh tương đương từ queue, CDC hoặc file đầu vào. Xem [checklist để kiểm chứng](../templates/dev-review.md#checklist-pipeline).

1. **Đúng nguồn trước khi ghi.** Checksum xác nhận nội dung. Đối chiếu thêm nguồn dự kiến, tenant hoặc instrument, endpoint hoặc topic, cửa sổ, schema, ID lượt chạy và phiên bản mapping giữa yêu cầu, manifest và dữ liệu gốc. Đổi nhãn nhưng giữ body phải bị phát hiện. Giữ dấu vết retry và chỉ chọn phản hồi hợp lệ theo hợp đồng. Replay từ Raw dùng cấu hình lịch sử và không gọi nguồn ngoài.
2. **Đúng phiên bản.** Phân biệt event time, bản sửa do nguồn cấp và thời điểm nhận. Chỉ dùng thời điểm nhận để phân xử khi hợp đồng cho phép. Cùng khóa và cùng phiên bản có giá trị mâu thuẫn thì áp dụng quy tắc phân xử đã chốt. Nếu chưa có, cách ly cả nhóm, giữ bản tốt đã công bố và chặn checkpoint vượt lỗi. Kết quả phải độc lập với thứ tự nhận.
3. **Ghi đúng mức.** Replay giống hệt phải giữ nguyên dữ liệu nghiệp vụ. Với đích hỗ trợ bỏ qua ghi, kiểm cả file hoặc transaction thực tế. Nếu receipt quyết định thứ tự, cùng giá trị với receipt mới hơn vẫn cần lưu mốc mới để chặn bản cũ đến muộn. Tách số dòng nhận, bị loại, thêm, sửa, chỉ cập nhật metadata, bỏ qua và chưa ghi do lỗi. Chỉ cộng ghi thành công sau khi đích xác nhận.
4. **Tiến checkpoint có điều kiện.** Kiểm độ phủ, khóa và partition trước khi tiến mốc theo đơn vị commit. Với luồng yêu cầu liên tục, giữ mốc cuối đã xác nhận khi có khoảng trống. Backfill cũ không làm lùi mốc hoặc tự nhảy qua khoảng thiếu. Đối chiếu state với đích thật theo từng khóa. Xác định người đọc thấy gì khi file đã thay nhưng transaction state thất bại.
5. **Tách độ mới khỏi trạng thái job.** Báo riêng độ trễ theo kỳ đã đóng, tuổi snapshot theo lúc nhận, độ phủ nguồn và kết quả thực thi. Đối chiếu danh mục kỳ vọng với danh mục thực có. Phân biệt kỳ rỗng hợp lệ, thiếu cả dataset và thiếu từng khóa. Với kiểm tra bắt buộc, sai phải trả lỗi cho caller hoặc scheduler.

## Khi công việc chia thành nhiều phần

Chọn đúng ranh giới có thể làm sai dữ liệu. Xem [ca R10–R15](../templates/dev-review.md#checklist-pipeline) khi phần đó thay đổi.

| Ranh giới | Cách kiểm và quyết định |
|---|---|
| Block đọc và lô ghi | Khi một khóa có thể xuất hiện ở nhiều block, chọn phiên bản trên toàn đơn vị commit và so với đích. Nếu từng block commit riêng, chứng minh cách tiếp tục từ block cuối đã xác nhận. Đối chiếu số ghi theo tầng, kể cả ghi lại bảng phục vụ. |
| Release và nhiệm vụ | So mã nguồn với image, manifest và graph thực nạp. Kiểm ID **và cạnh**, tài nguyên theo task, lịch chờ và writer ngoài scheduler. Chuẩn bị tài nguyên chung trước khi mở song song nếu các nhánh có thể tranh tạo schema hoặc bảng. |
| Kết quả thực thi và metadata | Xác định tập ID bắt buộc theo release và selector trước khi đọc kết quả. Kiểm trùng trước khi gom theo ID. Chỉ cho qua metadata tùy chọn khi đúng cả ID, loại và trạng thái. So ID thiếu, thừa, sai trạng thái. Một dòng metadata không thể bù một test thiếu. |
| Retry trong graph | Xác minh đúng run, release và lần thử mới nhất, kể cả khi lần cuối thất bại. Theo từng cạnh, xác nhận con dùng đúng phiên bản cha. Ưu tiên ID phiên bản. Nếu dùng thời gian thì cần đồng hồ tin cậy và cha hoàn tất trước khi con bắt đầu. Kiểm lại các bước phụ thuộc bị ảnh hưởng, kể cả test. |
| Công bố nhiều bảng | Nếu cần ảnh chụp nhất quán, kiểm bản ứng viên và quyền đọc, xác nhận run chưa bị thay thế dưới khóa rồi chuyển cả nhóm và trạng thái cùng giao dịch. Với nhiều kho, chỉ chuyển con trỏ tới phiên bản đầy đủ theo giao thức đã kiểm. Người đọc cần cố định cùng phiên bản qua các truy vấn và cache. |

Nếu build đã đạt nhưng bước xác minh lỗi, giữ artifact gốc. Chỉ retry riêng bước lỗi khi run còn hiệu lực, đầu vào và ứng viên không đổi, đủ bằng chứng và có quyền thực hiện. Nếu mất ACK, đọc trạng thái công bố bền vững trước. Nếu đã commit, xác minh kết quả theo hợp đồng idempotency. Không tự ghi lại bản cũ lên bản mới.

## Fixture tối thiểu để phản biện

Giả lập A v1 = 100, B v1 = 50, A v2 = 80, A v2 lặp, B v2 bị xóa. Với hợp đồng lấy phiên bản cao nhất và loại khóa đã xóa, kỳ vọng một A = 80. Đảo thứ tự, chèn lại B v1 sau tombstone, chạy hai lần. Kết quả đọc vẫn một A, không có B. Nếu cùng A v2 có hai số khác nhau, cần quy tắc xử lý xung đột. Đây là mẫu thảo luận, không tự gán quy tắc này cho mọi nguồn.

## Quyền và vận hành

- SQL/dbt dùng dialect, adapter, selector và test target theo repo. Ưu tiên reader với giới hạn cột, phân vùng, thời gian. LIMIT sau tổng hợp không đảm bảo ít dữ liệu bị quét. Chỉ build ghi dữ liệu khi đã có phạm vi cụ thể. Giữ artifact kiểm tra tách khỏi runtime.
- Với Airflow/Docker dùng chung, đọc runbook và chính sách tài nguyên hiện hành. Xác định consumer, job đang chạy, writer, khóa, pool, lịch gốc và release manifest liên quan. Không khởi động dịch vụ chỉ để đọc trạng thái, không xóa volume hay tự mở khóa. Nếu được phép thay đổi, cô lập đúng đích, giữ nguyên dự án khác và xác nhận lại trạng thái ban đầu.
- Khi xác minh chưa đủ, tách rõ kiểm tra parse, unit, dữ liệu cô lập, đối soát warehouse và quan sát sau publish. Xem [ca phi chức năng](../playbooks/non-functional.md) để chọn lỗi cần mô phỏng.

## Bằng chứng trước khi công bố

- Gắn từng điều kiện với một cặp fixture hợp lệ và sai đúng điều kiện đó. Tiền điều kiện được bảo đảm giới hạn miền kiểm thử. Nếu chưa quy định hành vi ngoài miền, ghi riêng câu hỏi thay vì tự thêm nhánh xử lý.
- Trước join, chốt grain hai phía và số bản ghi được phép khớp. Sau join so số dòng theo từng khóa với kỳ vọng độc lập, rồi so cả số đo từng nhóm. Kiểm hai ID có cùng giá trị để phát hiện mất dữ liệu do DISTINCT.
- Với SCD2, chốt quy ước biên và mốc thông tin sẵn có. Nếu dùng phiên bản mới nhất đã biết, lọc theo thời điểm biết rồi chọn phiên bản trước khi xét xung đột. Kiểm khoảng hiệu lực, khoảng trống thật và thay đổi thứ tự input khi được phép.
- Kiểm bản chuẩn bằng ví dụ tính tay và xác nhận từng biến thể sai bị đối chứng phát hiện. Nếu chuẩn lỗi, tạm ngừng kết luận, lưu bằng chứng gốc và chấm lại hai phía trên cùng đầu ra. Xem [hướng dẫn kiểm chứng](../tools/README.md#đối-chứng-trước-khi-chấm).
