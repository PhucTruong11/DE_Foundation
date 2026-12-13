# Phân tích hành vi · Người dùng có thật sự đi hết funnel?

**Quyết định** · Product muốn sửa checkout vì số người mua thấp. Trước khi phân công sprint, DE cần phân biệt thiếu tracking, đếm sai mẫu số và mất người dùng ở bước thanh toán.

## Hợp đồng giả lập

Một dòng nguồn là một sự kiện với `event_id`, `session_id`, loại, event time, ingestion time và sequence ổn định khi trùng giờ. Cohort là phiên có view trong ngày D giờ Việt Nam. Đo view → cart → purchase theo thứ tự trong cùng phiên và trong 30 phút kể từ view đầu. Mỗi phiên tính tối đa một lần. Ghi rõ lúc chốt đã đủ thời gian quan sát và độ trễ nạp.

| Phiên | Sự kiện theo thời gian | Có purchase | Hoàn tất đúng thứ tự |
|---|---|---|---|
| A | view 09:00, cart 09:01, purchase 09:03 | Có | Có |
| B | purchase 09:00, view 09:01, cart 09:02 | Có | Không |
| C | view 09:00, purchase 09:05 | Có | Không |
| D | view 23:55, cart 23:58, purchase D+1 00:04 | Có | Có |

**Kỳ vọng tính tay** · 4/4 phiên có purchase, 3/4 có đủ ba loại sự kiện, 2/4 có chuỗi hợp lệ. Cắt dữ liệu ở nửa đêm sẽ để sót D. Nếu các phiên xuất hiện nhiều ngày, cộng distinct theo ngày tạo số phiên-ngày, không phải số phiên duy nhất cả kỳ.

## Dev cần hỏi gì?

- B là đơn mua lại từ phiên trước hay sự kiện bị đảo thời gian? So log giao dịch với sequence và đồng hồ client. Không tự sắp theo giờ nạp.
- C dùng “mua ngay” hợp lệ hay thiếu tracking cart? Đối chiếu đường checkout và phiên bản app. Nếu có mua ngay, thiết kế nhánh KPI riêng.
- Nếu “hôm nay” dựa trên ngày nạp của nguồn, nhãn và truy vấn nào thể hiện khác biệt với ngày hành vi? Có dữ liệu ingest trễ cần sửa cohort cũ không?
- Với tìm kiếm, phân biệt `search_submitted`, `results_count=0` và không click. Ví dụ 10 lượt tìm, 4 không click, chỉ 1 có count 0 và 2 thiếu count. Tỷ lệ zero-result quan sát được là 1/8 trên tập đủ count, độ phủ 8/10. Nếu 2 lượt thiếu đều có thể là 0, tỷ lệ toàn bộ nằm trong 10–30%. Không suy ra 4/10.

**Hành động** · Kiểm tra B và C với đội tracking trước khi quy lỗi UX. Nếu tracking ổn, cắt conversion theo đường mua, thiết bị và cohort đã đủ thời gian. Theo dõi đồng thời coverage khi thay đổi funnel. Bài tập mở rộng là đảo giờ nạp của A, phát lại event cart, và kiểm tra kết quả không đổi theo hợp đồng.
