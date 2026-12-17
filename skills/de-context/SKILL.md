---
name: de-context
description: Giảm lượng context và token khi repo lớn, log dài hoặc khi đổi agent. Giữ bằng chứng, chỉ dẫn và rủi ro còn mở.
---

1. Bắt đầu bằng mục tiêu, 1–3 đường dẫn có khả năng quyết định câu trả lời, chỉ dẫn áp dụng và diff liên quan. Dùng [route.py](../../tools/route.py) với `--json` khi cần chọn mức và skill cho nhiệm vụ. Gửi phần `prompt` cho agent xử lý việc hẹp; khi đọc source thấy tác động khác dự kiến, đánh giá lại bằng `--observed`. Tránh gửi lại cả playbook nếu chỉ cần một ca.

| Nội dung | Fast | Standard | Critical |
|---|---|---|---|
| Đọc ban đầu | Dòng hoặc hàm đích | Hàm, caller, test | Đường đi dữ liệu và nơi công bố liên quan |
| Hướng dẫn | Bỏ phần tùy chọn | Chọn phần cần | Skill và playbook liên quan |
| Spec | Không tạo riêng | AC ngắn trong phản hồi hoặc PR | Hợp đồng, người đọc, giới hạn, phục hồi |
| Xác minh | Diff hoặc test đích | Ca biên và hồi quy | Đối soát, lỗi giữa chừng, retry, replay khi có tác động ghi |
| Đầu ra | 1–3 dòng nếu đủ | Thay đổi và bằng chứng | Kết quả theo AC và rủi ro còn lại |

2. Với Fast, gộp đọc đúng dòng hoặc hàm và kiểm đích. Xét tác động trước bản vá đầu. Gộp kiểm diff với test đích sau sửa, không đọc lại file khi diff đã đủ. **Kiểm liên kết nội bộ tối thiểu:** Link nội bộ rõ đích thì chỉ kiểm tồn tại file và đường dẫn tương đối, không mở đọc toàn bộ file đích. Có `#anchor` thì chỉ kiểm heading tương ứng ở file đích. Nếu nhiều đích cùng tên, chỉ đọc tiêu đề hoặc đoạn ngắn đủ phân biệt. Không tự tải nội dung bên ngoài.
3. Với PDF đọc mục lục và trang liên quan. Với log giữ run ID, lỗi đầu tiên có nguyên nhân, vài dòng quanh lỗi, mã thoát và số ca bị bỏ qua. Với warehouse chọn cột, khoảng thời gian và nhóm nhỏ. Tránh in payload hoặc môi trường.
4. Không nạp cả thư viện skill. Nạp skill **theo từng bước workflow**: ở Standard bám prompt ngắn và mục liên quan trong `rules/code.md` (không đọc toàn bộ 3 skill Plan/Code/Review hay `ai-dlc.md`); ở Critical chỉ đọc đúng skill khi vào bước đó (`stage_skills`). Dùng chung một sổ bằng chứng giữa Plan, Code và Review; tái sử dụng kết quả đã xác minh trong phiên (gắn SHA hoặc dấu thời gian), chỉ đọc lại hoặc chạy lại khi file thay đổi. Không đặt giới hạn token cứng làm bỏ sót phụ thuộc hoặc hướng dẫn bắt buộc.
5. Khi bàn giao, dùng [mẫu ngắn](../../templates/handoff.md). Giữ đường dẫn tới bằng chứng thay vì chép log. Đừng bỏ thất bại, bước cần quyền và giả định chưa chốt. Việc nhỏ chỉ cần trả kết quả 1–3 dòng.
6. Khi người dùng yêu cầu đo, ghi `input_tokens`, `cached_input_tokens`, `uncached_input_tokens`, `total_tokens` và `tool_calls` từ [benchmark.py](../../tools/README.md#đo-token-một-phiên) nếu có. Nếu thiếu, báo số byte, file hoặc dòng đã đọc dưới tên chỉ báo thay thế. Không quy đổi thành token hay công bố phần trăm tiết kiệm bằng cách bỏ kiểm tra cần thiết.
