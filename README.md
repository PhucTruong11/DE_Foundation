# Data Engineering Agent Toolkit

Bộ quy tắc, skill và công cụ Python để agent triển khai và kiểm chứng Data Engineering. Chọn Fast, Standard hoặc Critical theo tác động. Dùng checklist và benchmark để dev kiểm lại kết quả.

## Chọn việc bạn đang làm

Đọc [thử nghiệm contract trên hai dự án](docs/validation/2026-12-14-foundation.md) để chọn mức kiểm tra, hoặc [thử nghiệm trên LapLapTech](docs/validation/2026-12-13-laplaptech.md) để xem cách đối chiếu tốc độ, độ đúng dữ liệu và khả năng cài lại trên máy khác.

Với dự án mới, [công cụ cài đặt](ADOPTION.md) mặc định chỉ tạo hoặc nối `AGENTS.md` trỏ về kho chung. Dùng `--all-agents` để cài cả năm adapter. [Checklist pipeline](templates/dev-review.md#checklist-pipeline) và [bảng benchmark](templates/benchmark.md) dùng trực tiếp tại đây. Chỉ chọn `--mode copy` khi cần bản độc lập.

| Mục tiêu | Bắt đầu ở đây |
|---|---|
| Đưa bộ chung vào dự án khác hoặc thêm agent | [Cách cài, kiểm tra, cập nhật](ADOPTION.md) · [9 skill và quy tắc cốt lõi](rules/core.md) |
| Xây case study có thể bảo vệ | [Bộ câu hỏi theo 9 domain](domains/README.md) · [Mẫu case](templates/case-study.md) · [Tự chấm](rules/case-study.md) |
| Triển khai theo goal và plan | [Mẫu kế hoạch](templates/goal-plan.md) · [Ponytail và Superpowers cho DE](rules/code.md) |
| Thiết kế CDC, dedup, replay, publish | [Hợp đồng theo từng lớp](rules/pipeline.md) |
| Giảm chi phí và thời gian | [Tiết kiệm context](skills/de-context/SKILL.md) · [Đo hiệu năng](playbooks/performance.md) |
| Duyệt code do AI sinh | [Quy trình dev](playbooks/review.md) · [Phiếu review](templates/dev-review.md) · [Bàn giao](templates/handoff.md) |
| Đọc tài liệu theo vấn đề đang gặp | [Sổ tay cá nhân](library/README.md) · [Bản đồ trong thư viện](library/reading-map.md) |

## Thử trong 5 phút

Dùng `python tools/route.py "review replay nến 1h"` để lấy gợi ý ngắn. Xem [cách kiểm chứng test bằng mutation](tools/README.md#kiểm-thử-đột-biến) và chạy `python tools/replay.py candle` để kiểm bộ ca mẫu. [Kết quả A/B sau bốn thay đổi P0](docs/validation/2026-12-14-agent-p0.md) so sánh token, thời gian và số lỗi test phát hiện.

Khi đã có project, chạy `python tools/doctor.py <thư-mục-project> --all-agents` nếu dùng đủ năm agent. Chọn đúng nhóm bằng `--agent` khi chỉ dùng một số agent. Xem [công cụ và ví dụ](tools/README.md) để tra kinh nghiệm, kiểm hợp đồng và đo chi phí đối soát. Các công cụ dùng Python 3.10+ và thư viện chuẩn.

Đội vận hành thấy tổng thu ròng vẫn đúng. Liệu có thể dùng báo cáo để chọn kênh cần kiểm tra hoàn tiền? Mở [bài thực hành bán lẻ](examples/retail/README.md), tính tay trước khi xem đáp án, rồi chạy tại thư mục gốc với Python 3.10+ (thư viện chuẩn).

```powershell
python tools/reconcile.py examples/retail/expected.csv examples/retail/wrong.csv --key day channel --value net_vnd
python tools/reconcile.py examples/retail/expected.csv examples/retail/correct.csv --key day channel --value net_vnd
python -m unittest discover -s tests -v
```

Lệnh đầu cố ý trả mã 1. Lệnh sau phải trả 0. Đây là phép so hai đầu ra mẫu. [Hướng dẫn công cụ](tools/README.md) nêu giới hạn và cách dùng CSV của bạn.

## Kiểm tra Foundation trước khi dùng chung

[Foundation CI](.github/workflows/ci.yml) chạy bộ unittest trên Linux với Python 3.10 và Windows với Python 3.13 khi mở hoặc cập nhật PR và khi push vào `main`. Bộ test kiểm liên kết Markdown nội bộ, đường dẫn đến skill, cài lại adapter, gói copy độc lập, đối soát và bài bán lẻ. CI này chỉ kiểm Foundation. Khi áp dụng sang dự án khác, chạy test của dự án đó theo [AI-DLC](playbooks/ai-dlc.md).

## Dùng cho một thay đổi thực tế

| Lúc nào | Việc cần làm | Đầu ra |
|---|---|---|
| Nhận đề bài mơ hồ | [Phỏng vấn nghiệp vụ](playbooks/business.md) | Người quyết định, định nghĩa KPI, phản ví dụ |
| Trước khi code | [Quy trình AI-DLC](playbooks/ai-dlc.md) và [mẫu Spec](templates/spec.md) | Phạm vi, tiêu chí có mã, kết quả tính trước |
| Khi thiết kế | [Các ca phi chức năng](playbooks/non-functional.md) | Ngưỡng, cách gây lỗi có kiểm soát, cách phục hồi |
| Trước khi mở PR | [Git và GitHub](playbooks/git-github.md) | Diff có chủ đích và [mẫu PR kèm bằng chứng](.github/pull_request_template.md) |
| Khi duyệt | [Review code do AI sinh](playbooks/review.md) | Quyết định kèm lý do, điều kiện phát hành |

Ví dụ yêu cầu agent “Dùng de-discovery để làm rõ vì sao tỷ lệ giao đúng hạn giảm” hoặc “Dùng de-evidence-review đối chiếu PR với AC-02, ưu tiên rủi ro chạy lại”. Các skill này đọc từ workspace, không cài toàn máy.

## Thư viện tham khảo

[Thư viện Xóm Data](https://github.com/tunguyenn99/thu_vien_cua_xom_data) nằm trong `data_engineering_reference/`, có Git riêng và được kho gốc bỏ qua. [SOP AI-DLC](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/SOP%20AI-DLC%20cho%20Data%20Engineering.pdf) trang 1–4 là cơ sở của quy trình review. Các bài tập, ngưỡng minh hoạ, quy ước Git và câu hỏi ngành do DE Foundation bổ sung.

- Khi chưa rõ câu hỏi, xem [Analytical Thinking](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/01_Data_Foundations/Analytical_Thinking/).
- Khi khó xác định một dòng biểu diễn điều gì, xem [Data Warehousing](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/Data_Warehousing/).
- Khi thiết kế xử lý muộn và chạy lại, xem [ETL and Pipelines](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/).

Bản tham chiếu ban đầu ở [25c0a20](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c). Nếu mang kho gốc sang máy khác, xem [cách lấy lại thư viện](playbooks/git-github.md).
