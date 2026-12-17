# Mười bài tập nghiệp vụ cho pipeline dữ liệu

Chỉ mở mục khớp nhiệm vụ. Tất cả số liệu, ngưỡng và định nghĩa dưới đây **đều giả lập**. Chốt lại với chủ KPI trước khi sửa hợp đồng. Ngày D theo múi giờ nghiệp vụ của nguồn, cửa sổ dạng [đầu, cuối). Với mỗi ví dụ, thử nạp lại cùng lô, đảo thứ tự và cắt nguồn ở thời điểm chốt. Phân biệt số 0, chưa đủ thời gian quan sát và thiếu nguồn.

## Healthcare

**Điều phối lịch khám** · Có cần đổi giờ nhắc hẹn ở cơ sở A hay hệ thống đồng bộ chậm? Nếu bệnh nhân đổi lịch, cơ sở tính lượt cũ là hủy hay vắng?

- Lấy lịch và trạng thái đến khám từ hai nguồn. Mỗi lượt hẹn có khóa (cơ sở, mã lượt), liên kết tới lượt được thay thế. Chốt theo giờ hẹn, sau thời gian chờ đã thỏa thuận. Giữ giờ nhận trạng thái để dựng lại báo cáo tại lúc chốt.
- Giả sử 10 lượt đến hạn, 2 hủy đúng hạn, 1 chuyển lịch, 6 đã đến và 1 vắng đã xác nhận. Tỷ lệ vắng là **1/7**. Hai lần quét thẻ của một lượt vẫn tính một lần. Khi thiếu nguồn check-in, ghi chưa xác minh.
- Đối chiếu tổng theo cơ sở và ca với sổ hẹn. Nếu chỉ một ca thiếu dữ liệu, kiểm tra việc chuyển log trước khi thay đổi lịch nhắc. Dùng mã giả lập, không lấy hồ sơ người bệnh vào prompt, log, fixture hay ảnh minh họa. Xác nhận quyền đọc và mức tổng hợp trước khi chia sẻ.

## Ecommerce

**Đơn hàng và hoàn tiền** · Marketing cần doanh thu của nhóm đơn đặt hôm qua hay kế toán cần dòng tiền hôm nay? Khi trả hàng một phần, kênh nào chịu khoản hoàn?

- Tách dòng đơn (mã đơn, dòng), giao dịch thu/hoàn (mã giao dịch) và kiện giao. Đối chiếu từng nguồn theo đơn, tiền tệ và ngày phát sinh. Gộp từng phía về cùng grain trước join.
- Một đơn có hai dòng 60 và 40, thu 100 vào D, hoàn 15 vào D+1. Tính đến hết D+1, **nhóm đơn D còn 85**, dòng tiền ngày D+1 là **−15**. Join hai dòng với hai giao dịch rồi cộng lặp thành 170.
- Thử hoàn đến muộn và webhook lặp. Đối chiếu theo kênh bán gốc với sổ thu/hoàn. Nếu chỉ dashboard sai, tìm fanout trước khi quy kết hiệu quả chiến dịch.

## Shopping

**Giỏ hàng và hành vi mua** · Nên sửa bước checkout hay thay đổi cách nhận diện giỏ khi người dùng đăng nhập? Chốt thời hạn chờ và định nghĩa một giỏ đã có hàng.

- Lấy sự kiện thêm hàng và đơn xác nhận. Theo dõi từng giỏ gốc, ánh xạ giỏ khách sang giỏ sau đăng nhập theo hiệu lực. Dùng cửa sổ 24 giờ từ lần thêm đầu trong ví dụ này.
- Có 10 giỏ thật, 8 đã đủ 24 giờ, 3 trong số đó chuyển đổi. Tỷ lệ bỏ giỏ **5/8**. Hai giỏ chưa đủ tuổi không vào mẫu số. Hai đơn từ một giỏ chỉ tạo một chuyển đổi.
- Thử mua ở đúng biên 24 giờ và đổi thiết bị. So tỷ lệ thiếu ánh xạ giữa web và app trước khi kết luận khách bỏ mua. Không dùng số dòng hàng làm mẫu số.

## Social

**Tiếp cận nội dung** · Bài viết tiếp cận ít người hơn hay cùng nhóm người xem nhiều lần hơn? Xác định xem nhóm báo cáo tối ưu người tiếp cận hay lượt hiển thị.

- Loại sự kiện trùng theo ID. Tính reach trên tài khoản duy nhất của bài trong kỳ theo giờ hiển thị. Dùng lượt tương tác từ những tài khoản đủ điều kiện. Chốt cách xử lý bot và tài khoản đã xóa.
- Ngày 1 có A, A, B. Ngày 2 có A, C. Cả kỳ có **5 lượt, 3 người**, cộng reach ngày ra 4. Nếu A tương tác hai lần, tỷ lệ người tương tác là **1/3**.
- Thử nhận lại cùng impression, thêm một tương tác không có impression và sửa trạng thái bot muộn. Đối chiếu độ phủ sự kiện theo phiên bản app. Tránh suy ra danh tính từ ID ẩn danh.

## Education

**Hoàn thành khóa học** · Có cần tăng hỗ trợ lớp mới hay đơn giản là lớp chưa kết thúc? Khi học lại, chỉ số đếm người hay lượt đăng ký?

- Nguồn đăng ký và hoàn thành, một dòng mỗi (lớp, mã đăng ký). Chốt sau hạn của từng lớp. Xác minh trạng thái rút đúng hạn và ánh xạ học viên đăng ký lại.
- 12 đăng ký, 2 rút được loại, 7 hoàn thành trong 10 lượt đủ điều kiện. Tỷ lệ **70%**. Cấp lại chứng nhận cho cùng lượt vẫn là 7.
- Thử chuyển lớp và nhận kết quả muộn. Đối chiếu danh sách đủ điều kiện với lớp đã đóng, tách nhóm còn học trước khi đề xuất can thiệp.

## Logistics

**Cam kết giao hàng** · Có cần chuyển tuyến vì trễ hẹn? Người mua cần đủ đơn hay nhà vận chuyển đo từng kiện?

- Đối chiếu đơn với toàn bộ kiện dự kiến và scan giao thành công. Dùng hạn đã cam kết tại thời điểm mua, lưu thay đổi hẹn riêng. Đơn đúng hạn khi tất cả kiện bắt buộc giao đúng hạn.
- Đơn A có 2 kiện, 1 trễ. B có 1 kiện đúng hạn. Kết quả **1/2 đơn** so với **2/3 kiện** đúng hạn. Lấy thời gian giao đầu tiên của cả đơn sẽ bỏ sót lỗi.
- Thử thiếu scan của kiện cuối khi nguồn bị gián đoạn. Tách trạng thái chưa xác minh, xem lại độ trễ scan theo hãng trước khi đổi tuyến.

## Hospitality

**Công suất khách sạn** · Có nên mở thêm phòng hay số đêm phòng khả dụng đang bị giảm bởi bảo trì? Xác nhận ngày lưu trú theo giờ địa phương từng cơ sở.

- Ghép lịch phòng và lưu trú tại (cơ sở, phòng, đêm). Tính đêm nhận phòng, loại ngày trả. Loại phòng đóng theo khoảng hiệu lực và giữ lịch sử đổi phòng.
- Hai phòng trong hai đêm có 4 đêm phòng. Một đêm bảo trì, hai đêm đã ở. Công suất **2/3**, đếm theo đặt chỗ sẽ sai khi một đặt chỗ trải nhiều đêm.
- Thử check-out và nhận khách mới cùng ngày, chống đếm trùng một đêm. Đối chiếu với sổ trực đêm. Công suất tăng do giảm mẫu số chưa cho thấy cầu tăng.

## SaaS

**Giữ chân khách hàng** · Nhóm chăm sóc cần cứu tài khoản rời đi hay tập trung khách hạ gói? Chốt thời điểm chấm dứt hiệu lực và cách quy đổi chu kỳ thanh toán.

- Theo dõi tài khoản và gói đang hiệu lực ở đầu và cuối tháng. Theo từng tiền tệ, chuẩn hóa doanh thu định kỳ theo tháng (MRR). Tách tiền thu trước, phí một lần và khách mới.
- Đầu kỳ A có 60, B có 40. Cuối kỳ A tăng lên 80, B rời, C mới vào 50. **Còn 1/2 tài khoản cũ, giữ 80/100 doanh thu nhóm cũ**, tổng cuối kỳ 130.
- Kiểm đăng ký hủy hôm nay nhưng hết hạn tháng sau. Đối soát tăng, giảm, rời, mới với hai snapshot. Tổng tăng vẫn có thể che khách rời.

## Payments

**Đối soát giao dịch** · Cần xử lý giao dịch thu hai lần hay thông báo bị gửi lặp? Chốt mã nghiệp vụ dùng xuyên các lần thử và thời điểm bên xử lý xác nhận.

- Lưu từng attempt, gộp theo mã giao dịch đã xác nhận. Tách giữ chỗ, thu, hoàn và tiền thực về theo ngày, tiền tệ và trạng thái. Dùng số nguyên theo đơn vị nhỏ nhất của ví dụ.
- Một lần giữ chỗ 100, thu thành công 100 báo hai lần cùng ID và hoàn 30. Giá trị thu ròng **70**, chờ đối chiếu với bảng quyết toán. Hai lần thu có ID khác nhau cần điều tra riêng.
- Thử hoàn đến trước xác nhận thu, mất ACK và replay. So hai chiều với file quyết toán, tách phí và lệch kỳ. Không đưa thông tin thẻ hay khóa truy cập vào dữ liệu thử.

## Manufacturing

**Chất lượng dây chuyền** · Nên điều chỉnh công đoạn đầu hay chi phí sửa lại đang che lỗi? Chốt thế nào là lượt thử hợp lệ ở một công đoạn.

- Ghép nhật ký máy với kết quả kiểm tra theo (nhà máy, serial, công đoạn, lần thử). Xếp theo thứ tự thử tại máy, ghi riêng giờ nhận. Dùng ca sản xuất có thể qua nửa đêm.
- 10 sản phẩm, 8 đạt lần đầu. Hai sản phẩm lỗi được thử lại, một đạt. Tỷ lệ đạt lần đầu **8/10**, tỷ lệ đạt cuối **9/10**. Có 12 lượt thử.
- Thử gửi lại kết quả đầu sau lần sửa. So số serial và số lần thử theo máy với sổ ca trước khi kết luận tỷ lệ lỗi giảm.
