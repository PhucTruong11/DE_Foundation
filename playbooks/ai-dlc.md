# Từ yêu cầu đến phát hành

Áp dụng [SOP của Xóm Data](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/SOP%20AI-DLC%20cho%20Data%20Engineering.pdf) trang 1–4. Trang 2 là trọng tâm khi review. Trang 3 phân vai và cho phép rút gọn theo rủi ro.

Khi áp dụng sang repo khác, dùng lệnh test, nhánh đích và môi trường thật của repo đó. Các lệnh thực hành bán lẻ chạy từ thư mục chứa bộ DE Foundation.

| Loại việc | Đường đi ngắn | Bằng chứng cần bàn giao |
|---|---|---|
| Mới hoặc đổi KPI | [Khám phá](../skills/de-discovery/SKILL.md) → [Spec](../templates/spec.md) → [Plan](../templates/goal-plan.md) → triển khai | Ví dụ đối lập, đối soát cũ/mới, ảnh hưởng lịch sử |
| Bug pipeline | Ca tái hiện → tìm bước đầu tiên sai → [quy tắc code](../rules/code.md) → hồi quy | Ca đỏ/xanh, replay, vùng ngoài phạm vi không đổi |
| Tối ưu | [Đo gốc](performance.md) → đổi một yếu tố → so dữ liệu → đo lại | Số liệu cùng điều kiện, kết luận giữ hay bỏ |
| Đọc và review | [Review](review.md) → [phiếu của dev](../templates/dev-review.md) | Phát hiện xếp theo tác động, test tái hiện, giới hạn |
| Bàn giao | [Tóm tắt](../templates/handoff.md) → xác thực lại phiên bản | Phần còn mở, lệnh tiếp theo, quyền có sẵn |

## Chọn mức kiểm chứng

| Mức | Ví dụ | Bằng chứng tối thiểu đề xuất |
|---|---|---|
| Nhỏ | Đổi nhãn, sửa tài liệu | Ý định, một ví dụ trước/sau, kiểm tra link hoặc ảnh |
| Thường | Thêm cột theo quy tắc có sẵn | Spec ngắn, ví dụ tính tay, test ca biên và đối soát phần bị ảnh hưởng |
| Cao | Đổi grain, tiền, PII, phân vùng ghi, lịch sử, watermark | Người sở hữu chốt nghĩa, Spec có phiên bản, thử lỗi và chạy lại trên môi trường cô lập, kế hoạch staging và phục hồi |

Nếu một thay đổi nhỏ về code có thể làm sai báo cáo đã chốt, chọn mức cao. Khi làm một mình, viết kỳ vọng và lưu lại trước, rồi mới chuyển sang vai trò triển khai. Ghi rõ phần chưa có người thứ hai kiểm tra.

## Bốn bước

Với một thay đổi xuyên nhiều lớp, giữ một dòng bằng chứng cho mỗi tiêu chí trong PR hoặc runbook. Chọn ca thử theo [checklist pipeline](../templates/dev-review.md#checklist-pipeline). Giữ ID của Spec khi dùng lại một ca như R5 cho nhiều tiêu chí.

| AC minh họa | Giả định và input | Kỳ vọng độc lập | Dev xác minh thế nào |
|---|---|---|---|
| AC-01 · Incremental | 5 mã, mỗi mã 3 kỳ mới và 4 kỳ chồng, mỗi kỳ một dòng | 15 khóa mới, 20 khóa cũ, checkpoint từng mã tiến 3 kỳ | So tập khóa trước/sau và mốc từng mã. Kiểm log ghi thực cho 20 khóa cũ |
| AC-02 · Backfill | 24 kỳ còn thiếu trước đầu lịch sử với cùng 5 mã | 120 khóa thêm, checkpoint không lùi | So hai chiều theo mã và kỳ. Chạy lại lô, kiểm cả dữ liệu lẫn state |

Các số trên là kỳ vọng giả lập. Ghi NOT_RUN đến khi có bằng chứng thực thi đúng phiên bản và môi trường.

1. **Chốt ý định.** Người phụ trách nghiệp vụ đưa ra một quyết định và hai ví dụ trái ngược. Lead cùng AI rà [câu hỏi](business.md), chọn thuật toán, ghi vào [Spec](../templates/spec.md). Lead xác nhận phiên bản, người duyệt, tiêu chí bắt buộc. Khi chưa rõ “đơn hoàn nằm ở ngày nào”, ghi hai cách tính và chênh lệch trên một đơn.
2. **Triển khai đúng phạm vi.** Người thực hiện chia theo từng tiêu chí, ghi file đích và lệnh kiểm tra. Viết trước ví dụ chuẩn độc lập. Xử lý trường hợp bình thường, ca biên rồi rủi ro ghi. Nếu phát hiện mâu thuẫn làm đổi kết quả, tách phần đó để người có trách nhiệm quyết định và cập nhật Spec. Giữ nguyên các phần đã thống nhất.
3. **Lập bằng chứng.** Gắn từng mã AC/NFR với input, kỳ vọng, thực tế và lần chạy trong [PR](../.github/pull_request_template.md). Chỉ ra số dòng, tập khóa, tổng theo lát cắt và mẫu sai đã ẩn danh. Ghi rõ môi trường, cửa sổ, phiên bản code và những gì chưa chạy.
4. **Duyệt và phát hành.** Reviewer tính lại một ca độc lập, thử làm test thất bại rồi đọc vùng rủi ro theo [hướng dẫn](review.md). Lead quyết định merge. Với thay đổi rủi ro cao, người vận hành đối chiếu bản cũ và mới ở staging, phát hành giới hạn sau khi được phép, theo dõi một chu kỳ đủ dữ liệu và quay lại bản đã kiểm chứng nếu ngưỡng bị vi phạm.

## Mô hình ghi mẫu cho một phân vùng

- **Write** — Ghi vào vùng tạm riêng cho lần chạy. Cố định snapshot nguồn, cửa sổ và phiên bản logic.
- **Audit** — Kiểm tra đầu vào đã hoàn tất, khóa duy nhất, số bản ghi bị loại, phép đối soát độc lập và các phân vùng ngoài phạm vi không đổi.
- **Publish** — Chuyển phiên bản đọc bằng cơ chế đã kiểm tra trên hệ đích. Chỉ tiến watermark khi bản công bố đã bền vững. Nếu hai thao tác tách rời, lưu mã phiên bản để lần chạy lại nhận ra bản đã xuất và hoàn tất trạng thái, tránh ghi nhân đôi.
- **Recover** — Khi lỗi trước công bố, người đọc vẫn thấy bản cũ. Khi phát hiện sai sau công bố, ngăn ghi chồng, xác định người tiêu thụ bị ảnh hưởng, phục hồi phiên bản cùng checkpoint tương ứng và đối soát lại. Kiểm tra cả cache hoặc file đã xuất đi.

Đây là mẫu thiết kế. Từng dự án phải chứng minh hành vi thực tế của hệ lưu trữ trước khi tuyên bố ghi nguyên tử.
