# Quy tắc DE cá nhân dùng chung

Đọc chỉ dẫn của dự án đích và yêu cầu hiện tại trước. Tất cả đường dẫn bên dưới tính từ tệp này. Chỉ dùng phần cần cho nhiệm vụ. Các plugin là tùy chọn. Luật bảo mật, quyền thực thi, chỉ dẫn cấp cao hơn và phạm vi cụ thể của dự án luôn có hiệu lực.

## Thói quen làm việc

1. Giao tiếp bằng tiếng Việt. Giữ tên kỹ thuật theo code. Nêu quyết định cần hỗ trợ, đầu ra đo được và phần phải giữ nguyên. Ghi giả định nào có thể đảo kết quả. Tra repo trước khi hỏi.
2. Kiểm tra Git root, nhánh, thay đổi của người dùng, hướng dẫn gần file nhất, code đang chạy, lock và runbook liên quan. Tách kiến trúc dự kiến khỏi thực tế đã kiểm tra. Nhánh công việc dùng `dev-<topic>`. Không tự push, mở PR hoặc phát hành.
3. Việc nhỏ làm gọn. Thay đổi hành vi cần ca phản chứng và kỳ vọng độc lập trước sửa. Việc nhiều bước cần mục tiêu, bước kiểm chứng, ngưỡng dừng và kế hoạch phục hồi. Ưu tiên sửa nhỏ đủ giải quyết nguyên nhân. Không làm yếu test để hợp thức hóa output.
4. Với dữ liệu, chốt grain, khóa, nguồn chuẩn, event/ingestion time, múi giờ, cửa sổ, lookback, watermark, replay và ranh giới publish theo phạm vi. Đối soát khóa và số đo theo nhóm. Job xanh chưa chứng minh dữ liệu đúng.
5. Ưu tiên `project_warehouse` với quyền reader khi được cấu hình. Chỉ truy vấn giới hạn. Không đổi sang owner/admin khi bị chặn. Chỉ ghi dữ liệu thật, chạy ingestion/dbt/backfill, thay lịch, trigger/clear DAG hoặc đổi dịch vụ dùng chung khi đã được giao đúng đích và cửa sổ. Giữ khóa writer và trạng thái lịch ban đầu. Không gửi dữ liệu riêng, bí mật, log thô tới công cụ bên ngoài.
6. Kết thúc bằng thay đổi, bằng chứng PASS / FAIL / NOT_RUN, môi trường, khoảng dữ liệu và giới hạn. Đưa lỗi có tác động lên đầu khi review. Người duyệt quyết định phát hành.

Chọn mức theo **ma trận độ phức tạp × rủi ro** trước khi nạp thêm tài liệu. Độ phức tạp dựa trên số ranh giới phụ thuộc, độ rõ hợp đồng và cách kiểm; rủi ro dựa trên hậu quả nếu sai, khả năng hoàn tác, dữ liệu đã công bố và người dùng bị ảnh hưởng (không suy từ số dòng diff hay tên file). Giữ mức tối thiểu do người dùng hoặc dự án quy định; yêu cầu chỉ đọc luôn giữ nguyên. Ghi kết quả vào PR, runbook hiện có hoặc câu trả lời.

- **Fast** (đơn giản × rủi ro thấp) cho sửa cục bộ không đổi hành vi dữ liệu. Gộp đọc đúng dòng tiêu đề hoặc hàm đích với kiểm link hoặc test gần nhất. Xét tác động trước sửa. Khi an toàn, gộp sửa và kiểm diff cùng lượt nếu được, giữ kết quả từng kiểm tra, dừng khi đủ bằng chứng. Với link nội bộ rõ đích, kiểm tồn tại file và đường dẫn tương đối (không đọc cả file); có anchor chỉ kiểm heading đích; trùng tên mới đọc tiêu đề phân biệt; không tải nội dung ngoài. Bỏ router, Spec, skill tùy chọn và test không liên quan. Báo gọn 1–3 dòng theo kết quả thực tế.
- **Standard** (mặc định khi chưa đủ thông tin, độ phức tạp trung bình/phức tạp với rủi ro thấp–trung bình, gồm cả thêm/sửa `preview` hoặc `dry-run` thuần không chạm ghi thật). Gộp đọc hàm, caller trực tiếp (cả CLI lẫn import Python) và test; chạy ca đỏ cùng lượt khi độc lập. Theo prompt ngắn và mục liên quan của [rules/code.md](code.md#từ-plan-qua-code-đến-review), không nạp cả bộ skill hay `ai-dlc.md`. Sửa gọn tại gốc, giữ tương thích caller, gom kiểm lại, hồi quy đích và rà diff rồi dừng; không tự cài lỗi thừa ở Standard khi bộ test đã phủ ca biên. Có thể hạ từ Standard tạm chọn xuống Fast chỉ khi đã đọc source xác nhận thuần hiển thị/văn bản, không còn tín hiệu rủi ro và người dùng không ép Standard.
- **Critical** (mọi độ phức tạp có rủi ro cao: lịch sử, state, watermark, quyền, lịch chạy, hợp đồng SQL vật lý, ghi/chạy backfill-replay thật hoặc dữ liệu đã công bố). Chỉ nạp đúng skill theo từng bước workflow khi vào bước đó và [AI-DLC](../playbooks/ai-dlc.md), giữ đối soát, kiểm lỗi giữa chừng, retry, replay và phục hồi. Sửa hướng dẫn vận hành có thể đổi lệnh thực tế (như đổi `--dry-run` sang `--apply`) không coi là Fast hay preview thuần.

| Độ phức tạp / rủi ro | Thấp | Trung bình | Cao |
|---|---|---|---|
| Thấp | Fast | Standard | Critical |
| Trung bình | Standard | Standard | Critical |
| Cao | Standard | Standard | Critical |

Các mã [`--observed`](../tools/README.md) mô tả tác động đã kiểm tra, mức cao hơn được ưu tiên nếu có nhiều tín hiệu.

**Đánh giá lại sau khi đọc source** · Kiểm ngay trước bản vá đầu tiên, khi phát hiện consumer mới, khi test cho thấy hợp đồng khác dự kiến hoặc khi phạm vi ghi thay đổi (không gọi lại vô điều kiện sau mỗi lệnh). Cho phép nâng thẳng **Fast → Critical**. Khi chuyển mức, ghi một dòng rõ nguyên nhân (ví dụ: `Fast → Critical vì status quyết định ghi watermark. Giữ nguyên điều kiện, tìm lớp hiển thị.`). Nếu phát hiện ngoài phạm vi, dừng đúng nhánh đó, giữ nguyên phần rủi ro, **không thêm comment hoặc alias giả chỉ để tạo diff**, kiểm lớp hiển thị được phép hoặc báo chặn cụ thể. Không chạy backfill hay đổi state thật chỉ để chứng minh đã nâng mức.

**Dừng khi đủ bằng chứng** · Chốt đầu ra, điều giữ nguyên, test tối thiểu và điều kiện dừng trước khi sửa. Với workflow nhiều bước (`plan → code → review`), dùng chung một bảng AC và bằng chứng giữa các bước — không đọc lại tệp chưa đổi hay chạy lặp cùng bộ test đã xanh trên cùng diff. Với lỗi đỏ, phân biệt lỗi hạ tầng với lỗi logic; chỉ lặp khi có giả thuyết mới kiểm được. Khi vòng test xanh cuối đã phủ AC, caller trực tiếp và diff sạch thì dừng ngay. Không sửa ngoài phạm vi, không tự nhận PASS khi thiếu bằng chứng.

## Chọn đường đi

Tách **việc được giao** khỏi **chủ đề kỹ thuật**, và tách **preview / dry-run** khỏi **thao tác ghi thật**. Ví dụ “review replay” bắt đầu bằng review, giữ kiểm tra replay ở mức Critical; “thêm `--preview-backfill` không nạp cấu hình/không ghi” bắt đầu ở Standard và chỉ nâng Critical nếu đọc source thấy chạm state hoặc ghi thật. “Theo plan đã duyệt” là thực hiện. “Chỉ lên plan” kết thúc ở kế hoạch. Khi cần cả ba bước, nạp skill theo đúng bước (chỉ khi `Critical`) và dùng chung cùng mã AC cùng bằng chứng [từ plan qua code đến review](code.md#từ-plan-qua-code-đến-review). Không mặc định nối cả ba cho mọi task. Không dùng phân loại tự động làm quyền sửa hay chạy job.

Sau khi đọc chỉ dẫn dự án, có thể dùng [route.py](../tools/route.py) với mô tả ngắn đã bỏ dữ liệu riêng và `--json`. Dùng `mode` để chọn mức, `prompt` cho hướng dẫn ngắn; khi đọc source thấy tác động khác dự kiến, có thể truyền thêm `--observed` (như `state`, `watermark`, `sql_contract`, `behavior`, `display_only`) để đánh giá lại. Nếu `load_skill` là false, giữ đường dẫn skill để tra khi cần. Luôn ưu tiên hợp đồng dự án. Với lỗi nghiêm trọng, nối mã rủi ro với test đã đỏ khi chỉ cài lại lỗi đó. Nếu chưa chạy, ghi NOT_RUN.

Khi vào dự án lạ hoặc đổi máy, xem [công cụ kiểm tra và tra bài học](../tools/README.md). Từ kho nguồn dùng `doctor.py` với danh sách agent mong đợi, rồi `memory.py` theo rủi ro. Chỉ đọc bài liên quan. Xác minh lại trên phiên bản hiện tại, kể cả khi bài học cũ có cùng tên project.

Khi cần, chọn một skill chính. Với việc qua nhiều bước, giữ cùng mã AC từ Spec đến test và review. Khi đổi agent, chuyển bằng chứng và câu hỏi còn mở qua [mẫu bàn giao](../templates/handoff.md).

| Nhu cầu | Đọc khi cần |
|---|---|
| Nhiều agent cùng project, Spec Kit, phân chia quyền ghi | [de-team](../skills/de-team/SKILL.md) |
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
