# Data Engineering Agent Toolkit

**v1.0 Stable · 17/12/2026** — Router giữ mức Critical khi yêu cầu có bước replay thật và giữ bước code khi người dùng chỉ giới hạn phạm vi review diff. Xem [các ca hồi quy](tests/test_workflow.py) và [cách kiểm tra toolkit](#kiểm-tra-toolkit).

Bộ công cụ giúp **dev giao việc, kiểm tra và duyệt code do AI viết** cho các dự án Data Engineering. Agent dùng chung quy tắc qua tệp hướng dẫn của từng dự án. Các công cụ Python chạy cục bộ giúp dev kiểm tra hợp đồng dữ liệu, đối soát theo khóa và thử xem test có bắt được lỗi khi chạy lại pipeline hay không.

[Chạy thử](#chạy-thử-trong-5-phút) · [Áp dụng cho dự án](#áp-dụng-cho-dự-án) · [Kiến trúc](#kiến-trúc) · [Cây thư mục](#cây-thư-mục) · [Hướng dẫn theo công việc](#hướng-dẫn-theo-công-việc) · [Kết quả thử nghiệm](#kết-quả-thử-nghiệm)

## Kiến trúc

[![Sơ đồ tổng quan kiến trúc 3 tầng của Data Engineering Agent Toolkit gồm điều phối theo tác động (P1–P3), quy tắc/skill/bài học/cài đặt (Layer 2) và bộ công cụ kiểm chứng/CI (Layer 3).](docs/diagrams/01-system-overview.png)](docs/diagrams/01-system-overview.svg)

[Phóng to bản SVG](docs/diagrams/01-system-overview.svg) · [Xem bản PNG](docs/diagrams/01-system-overview.png) · [Quy tắc chọn mức](rules/core.md) · [Quy trình AI-DLC](playbooks/ai-dlc.md)

Số test trên poster là mốc của phiên bản trước đợt LapLapTech. Xem [bài học mới và số liệu thực tế](docs/validation/2026-12-17-laplaptech.md) hoặc chạy bộ test trên checkout hiện tại.

| Luồng | Thành phần | Cách hoạt động |
|---|---|---|
| **A1–A3** | Dự án đích, cài đặt và yêu cầu | [adopt.py](tools/adopt.py) gắn khối chỉ dẫn cho 5 adapter. Mặc định `link` dùng chung toolkit. Chỉ dùng `copy` khi cần gói độc lập. |
| **F1–F6** | Điều phối theo tác động (P1–P3) | Agent chọn mức theo độ phức tạp × rủi ro rồi đọc mã nguồn để đánh giá lại. [route.py](tools/route.py) là công cụ gợi ý tùy chọn, nhận tín hiệu qua `--observed`. Agent kiểm tra theo mức `Fast`/`Standard`/`Critical` rồi bàn giao cho dev. |
| **R1–R2** | Nâng mức rủi ro ẩn & hàng rào | Khi phát hiện rủi ro state, watermark, SQL hoặc công bố sau khi đọc nguồn, agent báo 1 dòng nâng thẳng `Fast → Critical` trước khi sửa và không tạo comment/alias giả. |
| **K1–K3** | Quy tắc, skill và bài học | [rules/core.md](rules/core.md) chọn trong 10 skill theo nhu cầu. [memory.py](tools/memory.py) chỉ đưa bài học đã xác minh (`verified`) khớp điều kiện áp dụng. |
| **V1–V3** | Kiểm chứng cục bộ, doctor và CI | [contract.py](tools/contract.py), [reconcile.py](tools/reconcile.py), [replay.py](tools/replay.py), [dbt_evidence.py](tools/dbt_evidence.py), [benchmark.py](tools/benchmark.py) và [doctor.py](tools/doctor.py) kiểm tra từng loại bằng chứng. Ghi `PASS`/`FAIL`/`NOT_RUN` theo phạm vi. |

Các quy tắc được agent và dev áp dụng qua tệp hướng dẫn. Để bắt buộc điều kiện phát hành, dự án cần cấu hình CI, review và quyền truy cập phù hợp. Các công cụ kiểm chứng chỉ kết luận trên đầu vào được cung cấp. Xem [giới hạn khi áp dụng](ADOPTION.md).

### Khi nào cần nâng mức kiểm tra?

| Mức | Ví dụ | Bằng chứng cần có |
|---|---|---|
| **Fast** | Sửa đường dẫn rõ đích trong README | Kiểm tệp đích, tiêu đề nếu có anchor và diff. Có thể bỏ qua router và Spec. |
| **Standard** | Sửa hàm tính KPI trên dữ liệu mẫu | Tính trước kết quả, tái hiện ca sai, kiểm lại sau khi sửa và chạy hồi quy liên quan. Dùng mức này khi chưa rõ tác động. |
| **Critical** | Đổi watermark, lịch sử hoặc bước công bố | Xác định khóa và cửa sổ, đối soát trước và sau, thử lỗi giữa chừng, retry, replay và phục hồi trên dữ liệu cô lập. |

Ví dụ, yêu cầu đổi nhãn `ok` thành `success` có vẻ chỉ liên quan đến hiển thị. Nếu code dùng `ok` để quyết định ghi watermark, agent chuyển thẳng **Fast → Critical**, giữ nguyên điều kiện ghi và tìm lớp hiển thị có thể sửa trong phạm vi được giao. Việc nâng mức không cấp thêm quyền chạy backfill hay ghi dữ liệu thật.

## Chạy thử trong 5 phút

Cần **Python 3.10+** và thư viện chuẩn. Chạy các lệnh từ thư mục gốc của toolkit. Nếu chưa có repo, dùng PowerShell để lấy mã nguồn.

```powershell
git clone https://github.com/PhucTruong11/data-engineering-agent-toolkit.git
Set-Location data-engineering-agent-toolkit
```

### Tổng đúng nhưng sai kênh bán

[Bài tập bán lẻ](examples/retail/README.md) có 5 dòng sự kiện giả lập. Khách mua hàng trên web rồi yêu cầu hoàn tiền qua app. Báo cáo cần trừ tiền ở **kênh bán ban đầu**. Cả hai báo cáo cùng có tổng thu ròng 180.000 VND. Thử đối soát theo ngày và kênh để biết báo cáo nào dùng được.

```powershell
python examples/retail/aggregate.py
python tools/reconcile.py examples/retail/expected.csv examples/retail/wrong.csv --key day channel --value net_vnd
python tools/reconcile.py examples/retail/expected.csv examples/retail/correct.csv --key day channel --value net_vnd
```

| Kết quả | Web | App | Đối chiếu với [kỳ vọng tính tay](examples/retail/expected.csv) |
|---|---:|---:|---|
| `wrong.csv` | 100.000 | 80.000 | `FAIL` · `changed=2` · mã thoát 1 có chủ đích |
| `correct.csv` | 80.000 | 100.000 | `PASS` · `changed=0` · mã thoát 0 |

Lệnh đầu tính lại từ sự kiện. Hai lệnh sau so sánh các CSV mẫu có sẵn. Nếu chỉ kiểm tổng, đội vận hành có thể điều tra nhầm kênh app.

### Kiểm tra replay

```powershell
python tools/route.py "review replay nến 1h" --json
python tools/replay.py candle
```

Lệnh đầu gợi ý `critical` và [de-pipeline](skills/de-pipeline/SKILL.md). Lệnh sau lần lượt cài từng lỗi vào mô hình mẫu để xem test có phát hiện được không. Kết quả mong đợi là `PASS` với `detected=9` trên 9 lỗi. Để kết luận pipeline thật không ghi lại dữ liệu cũ, cần đo số lần ghi tại đích trên cùng cửa sổ và tập khóa. Xem [kiểm thử đột biến](tools/README.md#kiểm-thử-đột-biến).

## Áp dụng cho dự án

Với dự án mới, chế độ **link** mặc định chỉ tạo hoặc nối một khối vào `AGENTS.md`. Agent đọc quy tắc từ checkout dùng chung. Trên Windows, hai repo cần nằm cùng ổ đĩa và agent phải đọc được cả hai.

Để thử mà không chạm vào repo đang làm, tạo thư mục tạm trong toolkit. Xem trước danh sách tệp rồi mới chạy `--apply`.

```powershell
$target = Join-Path $PWD.Path ("tmp/demo-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $target
python tools/adopt.py "$target" --agent agents
python tools/adopt.py "$target" --agent agents --apply
python tools/adopt.py "$target" --agent agents --check
python tools/doctor.py "$target" --agent agents
```

- **Dự án thật** · Đặt `$target` thành đường dẫn tới repo đã có. Bỏ bước tạo thư mục. Giữ cùng lựa chọn agent khi xem trước, ghi và kiểm tra.
- **Nhiều agent** · Lặp `--agent` cho từng công cụ hoặc dùng `--all-agents` cho cả năm. Xem [cách cài, cập nhật và tháo gói](ADOPTION.md).
- **Bản độc lập** · Dùng `--mode copy` khi agent chỉ đọc được repo đích. Gói chọn lọc nằm trong `.de-foundation/`. Chạy `doctor.py` và `memory.py` từ kho nguồn.

`doctor.py` kiểm tra chỉ dẫn đã cài. Thư mục thử chưa có commit nên có thể xuất hiện cảnh báo Git. Hai trường `data` và `runtime` vẫn là `NOT_RUN`. Để kiểm tra agent có hiểu chỉ dẫn, mở phiên mới và dùng [các câu hỏi thử](ADOPTION.md#kiểm-tra-agent-đã-hiểu).

## Phối hợp nhiều agent

Khi nhiều agent cùng làm một tính năng, [de-team](skills/de-team/SKILL.md) dùng cấu trúc spec → plan → tasks của [GitHub Spec Kit](https://github.com/github/spec-kit). Điều phối viên kiểm tra các task có thể làm song song, người ghi từng tài nguyên và điểm ghép.

```powershell
python tools/route.py "Chia việc cho 3 agent theo Spec Kit" --json
python tools/team.py examples/team/tasks.md
```

Trong [bài mẫu](examples/team/tasks.md), chỉ T002 và T003 sẵn sàng. Thử đổi vùng ghi của T003 thành `@db/state` trong bản tạm để thấy lỗi xung đột. Xem [quy ước bảng](tools/README.md#kiểm-tra-bảng-phân-công).

Skill hoạt động từ checkout dùng chung hoặc gói copy. Repo Spec Kit tùy chọn nằm ngoài Git trong `.local/upstream/spec-kit/` của toolkit. Liên kết đã cấu hình trên từng máy tiếp tục dùng được. Không cần khởi tạo Spec Kit, cài plugin hay chép bộ tài liệu vào từng project. Phiên mới đọc bản hiện tại trên máy, máy khác cần đồng bộ toolkit để có thay đổi này.

## Cây thư mục

Các tệp chính trong checkout của toolkit được nhóm theo nơi sử dụng. Tên thư mục gốc có thể khác nếu bạn đổi tên khi clone.

```text
data-engineering-agent-toolkit/
├── README.md                         Tổng quan và bài chạy thử
├── ADOPTION.md                       Cài đặt, kiểm tra và gỡ chỉ dẫn
├── AGENTS.md                         Điểm vào mặc định cho agent
├── CLAUDE.md                         Chỉ dẫn cho Claude
├── GEMINI.md                         Chỉ dẫn cho Gemini
├── .cursor/rules/de-foundation.mdc   Chỉ dẫn cho Cursor
├── .github/
│   ├── copilot-instructions.md       Chỉ dẫn cho Copilot
│   ├── pull_request_template.md      Mẫu PR kèm bằng chứng
│   └── workflows/ci.yml              Kiểm thử trên Linux và Windows
├── rules/
│   ├── core.md                       Chọn mức và skill
│   ├── code.md                       Triển khai và sửa lỗi
│   ├── pipeline.md                   Hợp đồng dữ liệu theo lớp
│   └── case-study.md                 Tiêu chí đánh giá case study
├── skills/                           Mỗi skill có một SKILL.md
│   ├── de-team/                      Chia việc theo Spec Kit
│   ├── de-discovery/                 Câu hỏi nghiệp vụ
│   ├── de-case-study/                Phân tích tình huống
│   ├── de-plan/                      Mục tiêu và kế hoạch
│   ├── de-code/                      Viết và sửa code
│   ├── de-pipeline/                  Ingestion, biến đổi và công bố
│   ├── de-evidence-review/           Kiểm chứng và review
│   ├── de-context/                   Chọn ngữ cảnh, tiết kiệm token
│   ├── de-performance/               Đo và tối ưu hiệu năng
│   └── de-git/                       Nhánh, commit và PR
├── playbooks/                        AI-DLC, nghiệp vụ, Git, review và vận hành
├── domains/                          Câu hỏi theo ngành và ví dụ KPI
│   ├── cases.md                      10 bài tập từ lịch khám đến chất lượng sản xuất
│   └── product.md, market.md, defi.md Hành vi, dữ liệu thị trường và DeFi
├── templates/                        Spec, kế hoạch, benchmark và bàn giao
├── tools/
│   ├── README.md                     Cú pháp, mã thoát và giới hạn
│   ├── adopt.py                      Cài chỉ dẫn cho dự án
│   ├── doctor.py                     Kiểm tra bản cài
│   ├── route.py                      Gợi ý mức và skill
│   ├── team.py                       Kiểm phạm vi ghi và thứ tự làm
│   ├── memory.py                     Tra bài học theo rủi ro
│   ├── contract.py                   Kiểm hợp đồng dữ liệu
│   ├── reconcile.py                  Đối soát CSV theo khóa
│   ├── replay.py                     Chạy bộ ca replay mẫu
│   ├── dbt_evidence.py               So ID và trạng thái trong artifact dbt build
│   ├── mutation.py                   Kiểm tra khả năng phát hiện lỗi
│   └── benchmark.py                  Đo thời gian, token và tổng hợp kết quả
├── examples/
│   ├── team/                         Bảng task phối hợp agent
│   ├── contracts/                    Hợp đồng mẫu cho nến và sự kiện
│   └── retail/                       Giao dịch, đáp án tính tay và CSV đối chứng
├── library/
│   ├── lessons.json                  Bài học và điều kiện áp dụng
│   └── reading-map.md                Tra tài liệu theo vấn đề
├── docs/
│   ├── diagrams/                     Sơ đồ kiến trúc SVG và PNG
│   └── validation/                   Báo cáo thử nghiệm và số liệu A/B
└── tests/                            Kiểm thử toolkit và ví dụ
```

## Hướng dẫn theo công việc

| Khi cần | Tài liệu và đầu ra |
|---|---|
| Làm rõ KPI | [14 chủ đề nghiệp vụ](domains/README.md) · [Phỏng vấn nghiệp vụ](playbooks/business.md) · [Mẫu case](templates/case-study.md) · [Tự chấm](rules/case-study.md) |
| Plan, code và review | [Chọn đúng bước](tools/README.md#chọn-context) · [Superpowers và Ponytail theo rủi ro](rules/code.md#từ-plan-qua-code-đến-review) |
| Chuyển mục tiêu thành tiêu chí nghiệm thu | [Mẫu Spec](templates/spec.md) · [Kế hoạch](templates/goal-plan.md) · [Ponytail và Superpowers cho DE](rules/code.md) |
| Thiết kế CDC, dedup và replay | [Hợp đồng theo lớp](rules/pipeline.md) · [Ca phi chức năng](playbooks/non-functional.md) · [Checklist pipeline](templates/dev-review.md#checklist-pipeline) |
| Điều tra build, retry và publish | [Kiểm artifact dbt](tools/README.md#kiểm-artifact-dbt-build) · [Đo DAG](playbooks/performance.md#khi-dag-có-nhiều-task) · [Tra bài học theo dấu hiệu](library/README.md#từ-sự-cố-tới-ca-kiểm-tra) |
| Giảm thời gian và chi phí | [Tiết kiệm context](skills/de-context/SKILL.md) · [Đo hiệu năng](playbooks/performance.md) · [Bảng benchmark](templates/benchmark.md) |
| Duyệt code do AI viết | [Quy trình review](playbooks/review.md) · [Git và GitHub](playbooks/git-github.md) · [Mẫu PR](.github/pull_request_template.md) · [Bàn giao](templates/handoff.md) |
| Tra bài học cũ | [Sổ tay](library/README.md) · [Bản đồ tài liệu](library/reading-map.md) · [Công cụ và ví dụ](tools/README.md) |

Thử giao cho [de-evidence-review](skills/de-evidence-review/SKILL.md) một yêu cầu chỉ đọc trên [bài bán lẻ](examples/retail/README.md).

> Đối chiếu AC-04 với test replay. Test chứng minh kết quả tính lại giống nhau hay còn chứng minh số lần ghi bằng 0? Chỉ ra tệp và dòng liên quan, nêu phần chưa kiểm tra. Không sửa code hoặc chạy backfill.

## Kết quả thử nghiệm

[A/B 8 phiên agent làm cùng tính năng backfill](docs/validation/agent-ab-2026-12-17/README.md) · Cả hai nhóm đạt cùng số ca CLI và phát hiện đủ 6 lỗi cài thử mỗi phiên. Trong bài này, dùng toolkit tăng 47,7% tổng token và 22,1% thời gian trung bình. Kiểm tra riêng trên LapLapTech phát hiện khác biệt khi gọi hàm từ Python.

[Định tuyến plan, code và review](docs/validation/2026-12-17-route.md) · Trên 84 đề giả lập, số ca đúng cả skill đầu và mức kiểm chứng tăng từ 46 lên 84. Token prompt giảm 17,0%, toàn bộ JSON giảm 2,5%. Chi phí mở CLI thay đổi ít. Số đo này chỉ tính đầu ra và thời gian router.

[LapLapTech trên ClickHouse thật](docs/validation/2026-12-17-laplaptech.md) · Với 36 task, trung vị replay trên kho thử giảm từ 319,2 xuống 184,8 giây khi giữ retry riêng từng model. Sau đó, một lượt `dbt build` thủ công cho thấy đếm dòng artifact có thể chặn nhầm việc công bố. Cả hai kết quả đã được chuyển thành ca kiểm tra trong toolkit. Đây là số đo giữa các cấu hình pipeline, tách biệt với A/B giữa các agent dưới đây.

Đợt [A/B ngày 15/12/2026](docs/validation/2026-12-15-impact-routing.md) dùng bản sao của **Stock_Prediction** và **laplaptech_pipeline**. Trong 48 lượt Codex V3, mỗi nhóm làm 12 việc nhỏ và 4 việc có rủi ro ẩn. Thời gian và tổng token dưới đây là trung bình mỗi lượt việc nhỏ.

| Nhóm | Thời gian | Tổng token | Việc nhỏ đúng | Nâng mức đúng khi gặp rủi ro ẩn |
|---|---:|---:|---:|---:|
| A · Chỉ nhận đề bài | 27,45 giây | 88.212 | 12/12 | 0/4 |
| P · Bộ quy tắc cũ `ce5ffa6` | 32,80 giây | 92.030 | 12/12 | 0/4 |
| B · Điều phối theo tác động V3 | 25,89 giây | 80.588 | 12/12 | 4/4 |

So với A, nhóm B giảm **5,69% thời gian** và **8,64% tổng token**. So với P, tổng token giảm 12,43%, còn dưới mục tiêu giảm 15%. Mẫu nhỏ và chỉ chạy trên bản sao. Các số này chưa đo chi phí review của dev hay hiệu năng pipeline thật.

[Xem CSV](docs/validation/2026-12-15-impact-routing.csv) · [Thử nghiệm contract](docs/validation/2026-12-14-foundation.md) · [A/B sau bốn thay đổi P0](docs/validation/2026-12-14-agent-p0.md) · [Đánh giá LapLapTech](docs/validation/2026-12-13-laplaptech.md)

## Kiểm tra toolkit

```powershell
python -m unittest discover -s tests -v
```

[Foundation CI](.github/workflows/ci.yml) chạy lệnh này trên Ubuntu với Python 3.10 và Windows với Python 3.13 khi có PR hoặc push vào `main`. Bộ test kiểm liên kết Markdown, đường dẫn skill, cài lại chỉ dẫn, gói copy độc lập và các công cụ đối soát. Mỗi dự án đích vẫn cần chạy bộ test của chính mình.

## Thư viện tham khảo

[Thư viện Xóm Data](https://github.com/tunguyenn99/thu_vien_cua_xom_data) là repo độc lập, có thể đặt tại `data_engineering_reference/`. Thư viện không đi kèm khi clone toolkit. [SOP AI-DLC](https://github.com/tunguyenn99/thu_vien_cua_xom_data/blob/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/SOP%20AI-DLC%20cho%20Data%20Engineering.pdf) trang 1–4 là cơ sở của quy trình review. Toolkit bổ sung bài tập, ngưỡng minh họa, quy ước Git và câu hỏi theo ngành.

- Khi chưa rõ câu hỏi, xem [Analytical Thinking](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/01_Data_Foundations/Analytical_Thinking/).
- Khi khó xác định một dòng biểu diễn điều gì, xem [Data Warehousing](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/Data_Warehousing/).
- Khi thiết kế xử lý muộn và chạy lại, xem [ETL and Pipelines](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c/05_Data_Engineering/ETL_and_Pipelines/).

Bản tham chiếu ban đầu ở [25c0a20](https://github.com/tunguyenn99/thu_vien_cua_xom_data/tree/25c0a2066d4dcbcfc62f1acc0e3cbcca7dd6176c). Nếu mang kho gốc sang máy khác, xem [cách lấy lại thư viện](playbooks/git-github.md).
