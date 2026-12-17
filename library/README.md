# Sổ tay DE cá nhân

[Bài học đã chọn lọc](lessons.json) lưu tập trung tại Foundation. Tìm bằng `python tools/memory.py replay`. Khi tổng kết dự án, đối chiếu lại bằng chứng và test ở đúng revision trước khi thêm một bản ghi qua review. Ghi rõ lỗi, cách xử lý, điều kiện áp dụng, ngoại lệ và số đo kể cả phần chậm hơn. Dùng đường dẫn tương đối trong repo nguồn, không chép dữ liệu, log thô, đường dẫn cá nhân hoặc bí mật. Tách bài học đã hết hiệu lực khỏi khuyến nghị hiện tại.

Kho đọc cục bộ `data_engineering_reference/` ở nhánh `dev-personal-library`. Nguồn ban đầu [Xóm Data · 25c0a20](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c). Các đường dẫn sách là gợi ý đọc theo chủ đề. Ghi chú áp dụng và ví dụ là của bộ Foundation.

| Khi gặp vấn đề | Chọn một tài liệu | Phải làm được sau khi đọc |
|---|---|---|
| Nhận yêu cầu “làm dashboard” | [Thinking with Data](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/01_Data_Foundations/Analytical_Thinking/Thinking%20with%20Data.pdf) | Viết lại thành quyết định, hành động, người dùng và phép bác bỏ |
| Funnel có vẻ quá đẹp | [Product Growth Metrics](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/01_Data_Foundations/Analytical_Thinking/Product%20Growth%20Metrics%20Cheat%20Sheet%20%20-%20Metrics%20Cheat%20Sheet.pdf) | Phân biệt reach, conversion và cohort trên [4 phiên](../domains/product.md) |
| Nghi sai số do chọn mẫu | [How to lie with statistics](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/01_Data_Foundations/Statistics_and_Math/How%20to%20lie%20with%20statistics.pdf) | Đưa ra mẫu số thay thế, nhóm mất dữ liệu và độ phủ |
| Join nhân bản hoặc sai lịch sử | [The Data Warehouse Toolkit](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/Data_Warehousing/The%20Data%20Warehouse%20Toolkit%20-%20Ralph%20Kimball%20%26%20Margy%20Ross-.pdf) | Tự vẽ grain từng bảng, kiểm tra 0/1/N và bản dimension đúng thời điểm |
| Retry, checkpoint, bản ghi muộn | [Designing Data-Intensive Applications](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/Designing%20Data-Intensive%20Applications.pdf) | Giải thích [mẫu CDC](../rules/pipeline.md) và hành vi khi mất ACK |
| Chậm hoặc tốn tài nguyên | [Spark · The Definitive Guide](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/Big_Data_and_Distributed_Systems/Spark%20-%20The%20Definitive%20Guide%20-%20Big%20data%20processing%20made%20simple.pdf) | Đưa ra một giả thuyết và [kế hoạch đo](../templates/benchmark.md) trước khi chọn công nghệ |
| Review code AI | [SOP AI-DLC](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/SOP%20AI-DLC%20cho%20Data%20Engineering.pdf) | Điền [phiếu review](../templates/dev-review.md) cho [ca bán lẻ](../examples/retail/README.md) |

## Từ sự cố tới ca kiểm tra

Đọc [báo cáo LapLapTech ngày 16–17/12/2026](../docs/validation/2026-12-17-laplaptech.md) khi cần số liệu gốc và giới hạn áp dụng. Để tiết kiệm context, chọn một dấu hiệu rồi chạy `python tools/memory.py "<từ khóa>"` tại kho chung.

| Dấu hiệu | Từ khóa | Phản ví dụ cần thử |
|---|---|---|
| Tăng RAM khi nạp nhiều dòng | `streaming` | Cùng ID ở hai block và lỗi block cuối |
| Dashboard lẫn hai phiên bản | `atomic gold` | Lỗi bảng cuối, đọc xuyên commit và mất ACK |
| Nhanh hơn nhưng phải retry cả tầng | `parallel` | Khởi tạo kho trống đồng thời và đo lại chi phí retry |
| Task con xanh sau khi cha chạy lại | `retry DAG` | Bằng chứng cũ dù test mới |
| Cache được chép nhưng chưa biết có dùng | `cache parse` | Sai checksum, khác release, nhiều lần thử |
| Build đạt, bước công bố từ chối | `dbt no-op` | Thay ID test giữ nguyên số dòng hoặc thêm metadata hợp lệ |
| Today trống dù ingestion vừa chạy | `today` | Nạp D−1 vào ngày D, kiểm nguồn trước khi kết luận |

Khi ghi bài mới, gắn revision chứa test và báo cáo. Nếu báo cáo đo bản khác, ghi rõ baseline và phạm vi. Nhãn `stack:<tên viết thường>` chỉ dành cho bài có thể chuyển sang dự án khác cùng công nghệ. Giữ trong `tags` thường nếu chỉ muốn hỗ trợ tìm kiếm. Mỗi bài phải có phản ví dụ, điều kiện áp dụng và ngoại lệ. Đổi trạng thái khi hợp đồng nguồn thay đổi.

## Ghi chú đầu tiên · Kết quả xanh vẫn có thể sai

Nguồn là SOP trang 2–3. Quy tắc áp dụng ở đây là tính đáp án trên dữ liệu nhỏ trước khi xem code. Với bài bán lẻ, nếu AI cùng gán khoản hoàn theo nơi tiếp nhận trong code và trong expected, cả test khóa lẫn tổng có thể xanh. Dev phải truy lại mã đơn và tự xác định kênh bán. [Lần chạy mẫu](../examples/retail/evidence.md) ghi nhận bản sửa giả tạo này làm hai khóa sai.

## Cách phát triển bộ riêng

Mỗi lần học hoặc gặp bug, lưu một ghi chú ngắn trong `library/` gồm nguồn và trang, câu hỏi dự án, nhận định, phản ví dụ, test hoặc lệnh kiểm chứng và điều kiện áp dụng. Chỉ đưa thành rule dùng chung khi đã nêu được ngoại lệ. Nội dung gắn riêng với một dự án ở lại dự án đó. Không mặc định mọi bài học cần cài thêm plugin.

Ghi chú và case do bạn quản lý ở kho gốc. Trang chào thư viện nằm ở nhánh cá nhân trong kho con, cần lưu riêng nếu chuyển máy. Xem [cách cập nhật](../playbooks/git-github.md).

## Vòng đời bài học

Dùng proposed cho giả thuyết. Ghi risk bằng mã ngắn dạng snake_case, counterexample bằng ca phản chứng đã lọc dữ liệu. Chỉ chuyển verified khi đã review kết quả tại revision với test và evidence tương đối trong repo nguồn. Khi luật hết phù hợp, chuyển deprecated và giữ bằng chứng để tra cứu. Xác minh lại applies và exclude trước khi chuyển sang dự án khác. Xem [bộ lọc](../tools/README.md#trạng-thái-bài-học).
