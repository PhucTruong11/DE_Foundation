# Hỏi gì khi bước vào một domain mới?

Một câu mở đầu dễ dùng trong cuộc họp là **“Lần gần nhất con số này thay đổi, anh/chị đã làm gì khác đi?”** Xin một tình huống có thật đã bỏ thông tin nhận diện. Nếu chưa có hành động cụ thể, hãy tìm người dùng cuối trước khi chọn bảng.

## Phỏng vấn trong 20 phút

| Thời gian | Hỏi người sử dụng | DE ghi lại |
|---|---|---|
| 0–5 phút | Ai ra quyết định, hạn cuối, chi phí báo nhầm so với bỏ sót? | Hành động, ngưỡng, chủ sở hữu, độ trễ chấp nhận được |
| 5–10 phút | Vẽ vòng đời một đối tượng. Ai tạo, sửa, hủy? Hai hệ thống bất đồng thì tin bên nào? | Sự kiện, trạng thái, khóa, nguồn chuẩn theo từng bước |
| 10–15 phút | Cho một trường hợp tính, một trường hợp loại và một trường hợp sát giờ chốt. Nếu nhận muộn thì sao? | Tử/mẫu, đơn vị, thời điểm hiệu lực, thời điểm biết, cách sửa lịch sử |
| 15–20 phút | Con số nào trên báo cáo cũ dùng để đối chiếu? Nếu nguồn thiếu thì người dùng muốn thấy gì? | Bộ mẫu tính tay, ngưỡng sai lệch, trạng thái thiếu dữ liệu, đầu mối xử lý |

## Sáu bài tập phỏng vấn

Các định nghĩa dưới đây là giả thuyết để thảo luận. Chốt lại với người sở hữu trước khi dùng cho dự án thật.

### 1. Bán lẻ trực tuyến · Kênh nào cần kiểm tra hoàn tiền?

- Hỏi vận hành xem cần số tiền thu trong ngày hay giá trị của nhóm đơn đặt hôm đó. Hoàn một phần có gắn với kênh bán ban đầu hay kênh tiếp nhận yêu cầu?
- Nếu đo dòng tiền, mỗi dòng nguồn là một giao dịch thành công với mã riêng. Cộng thu, trừ hoàn theo ngày phát sinh và kênh bán gốc. Đối soát theo kênh với sổ giao dịch.
- **Bẫy** — Một đơn trả hai lần và hoàn một phần. Khử trùng bằng mã đơn làm mất tiền. Cả hai kênh có thể sai dù tổng đúng. Thử [bài thực hành](../examples/retail/README.md).

### 2. Thanh toán · Khoản chênh nào cần chuyển cho đội đối soát?

- Hỏi đội đối soát về giờ khóa sổ, ngày nghỉ, phí theo lô, hoàn trả và mã tham chiếu chung. Tiền đã được chấp nhận có đồng nghĩa đã được thanh toán cho bên bán?
- Ghép giao dịch với bảng phân bổ của lô. So tiền thu trừ hoàn và phí với số thực nhận theo lô và loại tiền. Giữ riêng các khoản chưa đến hạn.
- **Phản chứng** — Thu 100, phí 2, nhận 98 có thể khớp. Nhận 0 trước ngày đến hạn cần trạng thái chờ. Xác minh với báo cáo lô và thời hạn trước khi mở sự cố.

### 3. Logistics · Có cần đổi nhà vận chuyển trên tuyến này?

- Hỏi chủ tuyến chốt theo ngày hứa hay ngày giao. Nếu khách dời lịch, giao nhiều kiện hoặc giao lại thì dùng cam kết nào?
- Thử đo số kiện giao đúng hạn chia số kiện đến hạn, loại hủy hợp lệ trước cutoff. Lấy phiên bản cam kết có hiệu lực, đối chiếu số kiện với manifest. Ghi riêng kiện chưa đủ trạng thái.
- **Phản chứng** — 100 kiện đến hạn, đã giao 90 và đều đúng giờ. Chỉ nhìn kiện đã giao cho ra 100%. Nếu 10 kiện còn lại đã quá hạn thực sự, tỷ lệ là 90%. Kiểm tra độ trễ đồng bộ máy quét trước khi quy trách nhiệm.

### 4. SaaS · Nên can thiệp ở bước onboarding nào?

- Hỏi Product xem đơn vị trả tiền là người dùng hay workspace. Sự kiện nào chứng minh nhận được giá trị? Tài khoản nội bộ và trial lặp lại xử lý ra sao?
- Ví dụ, tỷ lệ workspace tạo báo cáo đầu tiên trong 7 ngày kể từ đăng ký, trên nhóm đã quan sát đủ 7 ngày. So đăng ký với hệ thống tài khoản, so mốc kích hoạt với log tạo báo cáo thành công.
- **Phản chứng** — Một workspace có 12 người tạo báo cáo chỉ đóng góp 1. So cohort mới 2 ngày với cohort đủ 7 ngày có thể tạo xu hướng giảm giả. Cắt theo phiên bản ứng dụng để kiểm tra lỗi tracking.

### 5. Tồn kho · Kho nào cần bổ sung hàng trước ca sau?

- Hỏi điều phối viên phân biệt tồn vật lý, hàng giữ chỗ, hỏng và hàng đang chuyển. Đơn vị giao dịch là thùng hay sản phẩm? Số âm biểu diễn điều gì?
- Với mỗi SKU × kho × thời điểm chốt, kiểm tra tồn đầu + nhập − xuất ± điều chỉnh = tồn cuối theo sổ. Tính lượng bán được sau khi trừ phần bị giữ hoặc cách ly theo quy tắc đã chốt.
- **Phản chứng** — Hàng đã rời A nhưng chưa nhận ở B. Nếu cộng hàng đang chuyển vào tồn khả dụng của B có thể hứa giao sai. Đối chiếu cặp phiếu xuất/nhận và kiểm kê trước khi đề nghị nhập thêm.

### 6. Sản xuất · Dây chuyền nào cần ưu tiên bảo trì?

- Hỏi quản đốc ranh giới ca, thời gian nghỉ kế hoạch, bản ghi cảm biến mất tín hiệu, sự kiện dừng trùng nhau và quy tắc khi máy chưa chạy lại.
- Tính tổng thời gian hợp các khoảng dừng ngoài kế hoạch sau khi cắt theo ca, chia cho thời gian dự kiến chạy. Đối chiếu nhật ký vận hành và heartbeat thiết bị.
- **Phản chứng** — Hai cảnh báo 10:00–10:10 và 10:05–10:15 trên cùng một máy tương ứng 15 phút dừng. Cộng thẳng ra 20 phút. Tín hiệu thiếu cần được đánh dấu riêng.

## Chuyển quan sát thành insight có thể hành động

Mẫu ghi ngắn cho người ra quyết định:

> **Quan sát** · Chỉ số nào thay đổi bao nhiêu, so với mốc nào, ở nhóm nào, trên bao nhiêu đối tượng?
>
> **Độ tin cậy** · Nguồn đã đủ chưa, có đổi định nghĩa hoặc cơ cấu nhóm không? Giả thuyết nào còn cạnh tranh? Dữ liệu nào sẽ bác bỏ từng giả thuyết?
>
> **Hành động** · Ai cần làm gì trước thời điểm nào? Theo dõi chỉ số nào để xác nhận tác động và tác dụng phụ?

Ví dụ giả lập, giao đúng hạn giảm từ 96/100 xuống 90/100, tức 6 điểm phần trăm. Trong 10 kiện bị ghi trễ có 7 kiện cùng một máy quét. Đề nghị trưởng ca so giờ giao trên biên nhận với giờ đồng bộ trước khi chuyển tuyến. Nếu 7 biên nhận đều đúng hạn và chỉ log đến muộn, tính lại được 97/100. Khi đó việc cần làm là xử lý đồng bộ và hiệu chỉnh báo cáo. Nếu chưa có biên nhận, giữ kết luận ở mức giả thuyết.

Chuyển kết quả đã thống nhất vào [Spec](../templates/spec.md). Mỗi câu hỏi có thể đổi hành động nên sinh ra ít nhất một ví dụ kiểm chứng.
