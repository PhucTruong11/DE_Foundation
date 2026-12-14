# Quy tắc DE cá nhân dùng chung

Đọc chỉ dẫn của dự án đích và yêu cầu hiện tại trước. Tất cả đường dẫn bên dưới tính từ tệp này. Chỉ dùng phần cần cho nhiệm vụ. Các plugin là tùy chọn. Luật bảo mật, quyền thực thi, chỉ dẫn cấp cao hơn và phạm vi cụ thể của dự án luôn có hiệu lực.

## Thói quen làm việc

1. Giao tiếp bằng tiếng Việt. Giữ tên kỹ thuật theo code. Nêu quyết định cần hỗ trợ, đầu ra đo được và phần phải giữ nguyên. Ghi giả định nào có thể đảo kết quả. Tra repo trước khi hỏi.
2. Kiểm tra Git root, nhánh, thay đổi của người dùng, hướng dẫn gần file nhất, code đang chạy, lock và runbook liên quan. Tách kiến trúc dự kiến khỏi thực tế đã kiểm tra. Nhánh công việc dùng `dev-<topic>`. Không tự push, mở PR hoặc phát hành.
3. Việc nhỏ làm gọn. Thay đổi hành vi cần ca phản chứng và kỳ vọng độc lập trước sửa. Việc nhiều bước cần mục tiêu, bước kiểm chứng, ngưỡng dừng và kế hoạch phục hồi. Ưu tiên sửa nhỏ đủ giải quyết nguyên nhân. Không làm yếu test để hợp thức hóa output.
4. Với dữ liệu, chốt grain, khóa, nguồn chuẩn, event/ingestion time, múi giờ, cửa sổ, lookback, watermark, replay và ranh giới publish theo phạm vi. Đối soát khóa và số đo theo nhóm. Job xanh chưa chứng minh dữ liệu đúng.
5. Ưu tiên `project_warehouse` với quyền reader khi được cấu hình. Chỉ truy vấn giới hạn. Không đổi sang owner/admin khi bị chặn. Chỉ ghi dữ liệu thật, chạy ingestion/dbt/backfill, thay lịch, trigger/clear DAG hoặc đổi dịch vụ dùng chung khi đã được giao đúng đích và cửa sổ. Giữ khóa writer và trạng thái lịch ban đầu. Không gửi dữ liệu riêng, bí mật, log thô tới công cụ bên ngoài.
6. Kết thúc bằng thay đổi, bằng chứng PASS / FAIL / NOT_RUN, môi trường, khoảng dữ liệu và giới hạn. Đưa lỗi có tác động lên đầu khi review. Người duyệt quyết định phát hành.

Đọc skill và mẫu tại chỗ. Chọn các mục liên quan rồi ghi kết quả vào PR, runbook hiện có hoặc câu trả lời. Chỉ tạo tài liệu riêng ở repo đích khi có nhu cầu lưu trữ cụ thể.

## Chọn đường đi

Sau khi đọc chỉ dẫn dự án, có thể dùng [route.py](../tools/route.py) với mô tả ngắn đã bỏ dữ liệu riêng để chọn phần cần đọc. Ưu tiên đúng hợp đồng dự án. Với lỗi nghiêm trọng, nối mã rủi ro với test đã đỏ khi chỉ cài lại lỗi đó. Nếu chưa chạy, ghi NOT_RUN.

Khi vào dự án lạ hoặc đổi máy, xem [công cụ kiểm tra và tra bài học](../tools/README.md). Từ kho nguồn dùng `doctor.py` với danh sách agent mong đợi, rồi `memory.py` theo rủi ro. Chỉ đọc bài liên quan. Xác minh lại trên phiên bản hiện tại, kể cả khi bài học cũ có cùng tên project.

Chọn một skill chính. Với việc đi qua nhiều bước, dùng [AI-DLC](../playbooks/ai-dlc.md) để chọn mức kiểm chứng. Giữ cùng mã AC từ Spec đến test và review. Khi đổi agent, chuyển bằng chứng và câu hỏi còn mở qua [mẫu bàn giao](../templates/handoff.md).

| Nhu cầu | Đọc khi cần |
|---|---|
| Nhánh, commit, PR, xung đột, hoàn tác | [de-git](../skills/de-git/SKILL.md) |
| KPI mơ hồ, insight, nguồn chuẩn | [de-discovery](../skills/de-discovery/SKILL.md) |
| Làm case study có thể bảo vệ trước reviewer | [de-case-study](../skills/de-case-study/SKILL.md) |
| Chuyển goal thành Spec và bước làm | [de-plan](../skills/de-plan/SKILL.md) |
| Viết, sửa lỗi hoặc đơn giản hóa code | [de-code](../skills/de-code/SKILL.md) |
| Ingestion, CDC, SQL, dbt, publication | [de-pipeline](../skills/de-pipeline/SKILL.md) · [Checklist pipeline](../templates/dev-review.md#checklist-pipeline) |
| Test, mô phỏng lỗi, kiểm chứng phục hồi | [de-evidence-review](../skills/de-evidence-review/SKILL.md) · [Ca phi chức năng](../playbooks/non-functional.md) |
| Context dài, tốn token, đổi agent | [de-context](../skills/de-context/SKILL.md) |
| Giảm runtime, RAM hoặc chi phí | [de-performance](../skills/de-performance/SKILL.md) |
| Dev cần duyệt diff AI hoặc tái kiểm chứng | [de-evidence-review](../skills/de-evidence-review/SKILL.md) |

Nếu agent có skill gốc `data-pipeline-engineering`, dùng khi làm pipeline. Thêm `shared-airflow-operations` khi chạm vận hành dùng chung và `market-data-quality` cho crypto, DeFi, chuỗi giá. Thiếu plugin thì theo [hợp đồng DE](pipeline.md) và tài liệu của dự án đích. Không tự cài plugin.

**Bàn giao** · Mỗi agent tiếp nối cần biết mục tiêu, giới hạn quyền, đường dẫn tới file này, phần đã sửa, test đã chạy trên phiên bản nào và việc còn mở. Nếu chỉ đọc được chat, yêu cầu người điều phối cung cấp đúng nội dung cần thiết. Không tự nhận đã đọc tệp không truy cập được.
