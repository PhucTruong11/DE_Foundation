# DeFi · TVL giảm có đồng nghĩa người dùng rút vốn?

**Quyết định** · Đội nghiên cứu cân nhắc điều tra biến động TVL. Cần tách biến động giá, lượng tài sản và thay đổi phương pháp của nguồn.

## Mẫu tính tay

Giả định một tài sản, cùng protocol, chain, phạm vi và nguồn giá. TVL quy USD = lượng × giá tại cùng mốc. Khóa snapshot gồm định danh protocol, chain, token và thời điểm hiệu lực. Lưu thời điểm thu thập và phiên bản để tái dựng dữ liệu đã biết tại từng thời điểm.

| Ngày | Số lượng | Giá USD | TVL USD |
|---|---:|---:|---:|
| D | 100 | 10 | 1.000 |
| D+1 | 110 | 8 | 880 |

TVL giảm 120 USD (12%) nhưng lượng tăng 10%. Chọn quy ước đổi giá trước. Phần do giá bằng 100 × (8−10) = −200 USD. Phần do lượng bằng (110−100) × 8 = +80 USD. Hai phần cộng lại −120 USD. Ghi quy ước phân rã vì đổi thứ tự sẽ phân bổ phần tương tác khác đi.

## DE cần xác minh

- Số lượng có đổi do nạp/rút, phần thưởng, rebase hay sửa mapping token? Đối chiếu luồng sự kiện. Chưa đủ dữ liệu để gọi phần tăng là dòng vốn ròng.
- Có cộng trùng aggregate cấp protocol với các chain con, token bọc hoặc phần đã được tính ở lớp khác? Nêu rõ tập loại trừ và đối chiếu tổng độc lập.
- Dữ liệu nguồn được sửa hồi tố lúc nào? Nếu bản D được sửa ở D+3, báo cáo as-of D+1 chỉ dùng phiên bản biết trước cutoff. Giữ riêng series đã hiệu chỉnh.
- TVL là số dư tại thời điểm. Không cộng số dư nhiều ngày để tính dòng tiền. Fees và revenue cần hợp đồng riêng về cửa sổ và bên nhận.

**Hành động** · Trước khi báo có rút vốn, kiểm tra giá tham chiếu, thay đổi mapping và dữ liệu nạp/rút. Nếu chỉ có TVL tổng theo USD, nêu giới hạn phân rã và đề nghị lấy số lượng cùng giá theo tài sản. Kiểm lại trường hợp thêm một chain vào D+1 trước khi so tăng trưởng.
