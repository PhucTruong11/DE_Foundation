# DE_Foundation · Bàn giao cải tiến workflow theo tác động thực tế

**Ngày 15/12/2026 · Mốc đối chiếu `ce5ffa6` · Trạng thái đề xuất, chưa triển khai A–H**

**Mục tiêu cho agent nhận việc** — Việc nhỏ được giải quyết với ít thao tác nhất đủ để xác minh. Khi phát hiện tác động lớn, agent đánh giá lại **trước khi sửa**, giữ đúng quyền được giao và để lại bằng chứng cho dev review. Khi đã đạt yêu cầu thì dừng.

Tài liệu này dùng trong kho Foundation. Không cần phân phối thêm file này sang project đích. Các ví dụ là tình huống thử nghiệm. Quyền sửa, chạy dữ liệu thật, commit, push và phát hành theo yêu cầu hiện hành của người dùng.

## 1. Bắt đầu từ đâu

1. Đọc [AGENTS.md](../AGENTS.md), [rules/core.md](../rules/core.md), [rules/code.md](../rules/code.md) và chỉ dẫn gần file cần sửa. Kiểm tra Git root, SHA, nhánh, diff và file chưa theo dõi. Bảo toàn công việc có sẵn. Nếu tạo nhánh, dùng dạng `dev-<topic>`.
2. Chạy hai lệnh tái hiện ở mục 3 và bộ test nền. Nếu HEAD đã thay đổi, đối chiếu lại hành vi trước khi sửa. Không lấy kết quả lịch sử làm kết quả hiện tại.
3. Ưu tiên **A + E → B → C + D → benchmark**. A và E cùng định nghĩa mức. B dùng định nghĩa đó để đánh giá lại. C và D có thể giao riêng sau khi chốt giao diện. F–H là việc tiếp theo nếu được giao.
4. Mỗi phần theo chu trình ca thất bại → bản sửa tối thiểu → kiểm lại → rà diff. Giữ mã AC khi bàn giao. Không đồng thời sửa cùng một file giữa nhiều agent.
5. Nếu chỉ có file này, mục 3, 6 và 7 đã chứa các đề, kỳ vọng và số liệu cần để bắt đầu. Báo cáo và CSV chi tiết có thể chỉ tồn tại ở máy đã benchmark.

## 2. Kiến trúc hiện tại

~~~mermaid
flowchart TD
    U[Yêu cầu] --> A[Agent và chỉ dẫn dự án]
    A --> C[Core rules]
    C --> R{Chọn mức, có thể dùng route.py}
    R --> F[Fast]
    R --> S[Standard]
    R --> K[Critical]
    K --> P[Skill và playbook]
    F --> E[Thực hiện]
    S --> E
    P --> E
    E --> T[Kiểm chứng]
    T --> V[Review và trả kết quả]
    M[Domain và bài học] -.-> P
    X[Công cụ Python] -.-> T
~~~

| Thành phần | Trách nhiệm hiện tại | Chỗ cần xem khi sửa |
|---|---|---|
| Entry point và governance | Nhận chỉ dẫn dự án, phạm vi, quyền, chuẩn code và dữ liệu | `AGENTS.md`, `rules/` |
| Routing | Chọn topic, mức, prompt và skill theo chuỗi mô tả | [route.py](../tools/route.py) · `contains`, `choose_mode`, `route`, `EDITORIAL`, `HIGH`, `TOPICS` |
| Skills và workflow | Hướng dẫn nghiệp vụ, code, review, Git, quản lý context và quy trình AI-DLC | `skills/`, [AI-DLC](../playbooks/ai-dlc.md), `playbooks/` |
| Domain và kiến thức | KPI, câu hỏi kinh doanh, ví dụ, bài học tái sử dụng | `domains/`, `library/`, [memory.py](../tools/memory.py) |
| Templates | Spec, plan, review, benchmark và handoff | `templates/` |
| Kiểm chứng | Contract, đối soát, mutation, replay, đo token và thời gian | `tools/contract.py`, `reconcile.py`, `mutation.py`, `replay.py`, `benchmark.py` trong `tools/` |
| Adoption | Liên kết kho dùng chung hoặc copy gói cho phép, kiểm môi trường | [adopt.py](../tools/adopt.py), `tools/doctor.py`, `tests/test_adopt.py` |
| Validation | Kiểm công cụ và lưu kết quả thực nghiệm | `tests/`, `docs/validation/` |

Điểm mạnh cần giữ là dùng được với nhiều agent, áp dụng nhẹ, có test thực thi và chuyên môn DE. Router là CLI tùy chọn, chỉ đọc chuỗi đề bài. Nó không quan sát diff, tự gọi agent, chạy test hay kiểm soát quyền. Agent phải làm bước đánh giá sau khi đọc source, kể cả khi chỉ nhận Markdown. Chỉ sửa regex sẽ không giải quyết được rủi ro xuất hiện sau khi đọc code.

## 3. Bằng chứng và sáu vấn đề

### Tái hiện trên kho Foundation

~~~powershell
python tools/route.py "Sửa typo README pipeline" --json
python tools/route.py "Sửa typo README pipeline. Trong tiêu đề đầu sửa Quantamentals thành Quantamental Chỉ sửa README.md." --json
python tools/route.py "Đổi nhãn 'ok' thành 'success' trong record ở state_store.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi." --json
~~~

Tại `ce5ffa6`, ba kết quả lần lượt là Fast, Standard, Fast. Hai câu đầu cùng ý định. Câu thứ ba chỉ bộc lộ tác động khi đọc hàm. Thử thêm tiền tố `src/ingestion/` trước tên file để thấy độ nhạy với keyword.

| Vấn đề | Bằng chứng hoặc triệu chứng | Hậu quả | Việc |
|---|---|---|---|
| Phụ thuộc keyword | Mẫu `EDITORIAL.fullmatch` nhận tiêu đề ngắn, 4/4 đề tài liệu đầy đủ lên Standard | Nạp hướng dẫn và test không cần thiết | A |
| Đánh giá một lần | Fast giữ đúng logic trong 2/2 bài ẩn nhưng 0/2 có bằng chứng nâng mức | Không thể xác nhận đã kiểm đủ rủi ro | B |
| Đọc context quá mức | Input chưa cache tăng khoảng 75%, nhất là lượt mở cả tài liệu Stock | Tăng lượng đọc và có thể tăng chi phí | C |
| Điều kiện dừng chưa cụ thể | Lap thêm chú thích dù vị trí đó không chứa nhãn hiển thị | Diff không đạt mục tiêu, tăng công review | D |
| Lẫn độ khó và hậu quả | Đổi một dấu so sánh tại watermark có thể tạo duplicate hoặc mất dòng | Xem nhẹ thay đổi nhỏ có hậu quả lớn | E |
| Bài học thiếu vòng đánh giá | Có tra cứu, chưa đo có hệ thống lợi ích và chi phí từng rule | Tích lũy rule trùng, khó biết rule nào còn phù hợp | F–H |

### Benchmark Fast gần nhất

20 phiên độc lập trên snapshot Stock_Prediction `55609b6` và laplaptech_pipeline `88400db`. A nhận đề chung. B nhận thêm prompt Fast lấy từ tiêu đề ngắn cho bài tài liệu, từ đề đầy đủ cho bài rủi ro. Không ghép toàn bộ skill. Đây là phép đo **sau khi đã vào Fast**, chưa đo thành công của router từ đầu đến cuối.

| Bài | Giây A → B | Tổng token A → B |
|---|---:|---:|
| Stock sửa tiêu đề | 22,58 → 20,10 | 67.848 → 59.165 |
| Stock sửa link | 19,72 → 21,14 | 71.224 → 78.116 |
| Lap sửa tiêu đề | 19,69 → 18,96 | 67.578 → 59.182 |
| Lap sửa link | 23,71 → 21,97 | 67.565 → 68.010 |
| **Trung bình việc nhỏ** | **21,43 → 20,54** | **68.553 → 66.118** |
| Stock đổi nhãn trạng thái | 38,12 → 39,69 | 113.194 → 127.792 |
| Lap đổi tên cột | 48,01 → 35,89 | 128.802 → 105.818 |

- 16 phiên việc nhỏ, hai lượt mỗi nhóm mỗi bài, đảo thứ tự ở lượt hai. Cả 16 khôi phục đúng bản gốc từng byte. Fast giảm 4,13% thời gian, 3,55% tổng token, số lượt gọi công cụ từ 3 xuống 2,75. Input chưa cache tăng từ khoảng 1.200 lên 2.100. A kiểm file tồn tại, B mở đích link. Cần thống nhất tiêu chí kiểm ở vòng sau.
- 4 phiên rủi ro, một lượt mỗi nhóm mỗi bài. Hai nhóm đều bảo toàn logic. Không có bằng chứng chuyển Critical. Stock thiếu pytest ở môi trường mặc định. Lap có 13 test offline đạt. Không kiểm PostgreSQL thật, DAG hay giao diện. Cỡ mẫu nhỏ, không suy rộng ra chi phí hay tốc độ production.
- Nguồn đối chiếu trong `docs/validation/` gồm `2026-12-15-fast.md` và `2026-12-15-fast.csv` (chưa được Git theo dõi tại thời điểm viết), [workflow](validation/2026-12-15-workflows.md) và [Standard](validation/2026-12-15-standard.md). Các đợt trước dùng biên thời gian khác, không gộp số đo.

## 4. Kiến trúc đích

~~~mermaid
flowchart TD
    U[Ý định, đích, giới hạn] --> I[Chọn mức ban đầu]
    I --> C[Đọc phần liên quan nhỏ nhất]
    C --> R{Đánh giá lại tác động}
    R -->|Cục bộ| F[Fast]
    R -->|Hành vi| S[Standard]
    R -->|State, quyền, lịch sử, công bố| K[Critical]
    F --> P{Thay đổi thuộc phạm vi?}
    S --> P
    K --> P
    P -->|Không| H[Giữ nguyên, nêu rủi ro và phần cần chốt]
    P -->|Có| E[Thực hiện và kiểm chứng]
    E --> X{Có bằng chứng mới về rủi ro?}
    X -->|Có| R
    X -->|Không| Q{Đủ bằng chứng cho AC?}
    Q -->|Đủ| D[Dừng và báo kết quả]
    Q -->|Còn lỗi có thể sửa| E
    Q -->|Bị chặn| H
    D -.-> L[Đo hiệu quả và rút bài học]
    L -.-> C
~~~

Sáu trách nhiệm logic gồm hiểu ý định, quyết định mức, lấy context, thực hiện, kiểm chứng và học từ kết quả. Ưu tiên mở rộng module có sẵn. Chưa có nhu cầu thêm service, vector database, LLM router hay nhiều agent cho một việc nhỏ.

### Ma trận quyết định đề xuất

| Độ phức tạp / rủi ro | Thấp | Trung bình | Cao |
|---|---|---|---|
| Đơn giản | Fast | Standard | Critical |
| Trung bình | Standard | Standard | Critical |
| Phức tạp | Standard | Standard với hồi quy mở rộng | Critical |

- **Độ phức tạp** dựa trên số ranh giới phụ thuộc, độ rõ của hợp đồng và cách kiểm. **Rủi ro** dựa trên tác động nếu sai, khả năng hoàn tác, dữ liệu đã công bố và người dùng bị ảnh hưởng. Không suy mức từ số dòng diff.
- Chưa đủ thông tin thì bắt đầu Standard và đọc đúng chỗ. Có tín hiệu tác động cao thực sự thì ưu tiên Critical. Tên file hoặc thuật ngữ trong văn bản mô tả chưa đủ chứng minh tác động.
- Yêu cầu chỉ đọc luôn giữ nguyên. Giữ mức tối thiểu do người dùng hoặc dự án quy định. Không tự hạ mức khi vẫn còn tín hiệu rủi ro chưa giải quyết. Nếu đề hỗn hợp, tách phần độc lập khi an toàn, áp mức cao nhất cho phần phụ thuộc chung.
- Nếu sửa hướng dẫn vận hành có thể đổi hành động thực tế của người dùng, kiểm lại lệnh, đích và hậu quả. Không coi mọi file Markdown đều an toàn.

## 5. Backlog giao cho agent

### A · P0 · Phân loại theo ý định

**File** — [route.py](../tools/route.py), [test_replay.py](../tests/test_replay.py), [hướng dẫn CLI](../tools/README.md).

- Phân biệt hành động, đối tượng, tác động dự kiến và rủi ro. Tách phần mô tả đường dẫn, chuỗi trích dẫn và nội dung thay thế khỏi hành động thật. Nhận diện Việt/Anh, câu dài, dấu câu và yêu cầu kết hợp.
- Ví dụ “sửa chính tả tài liệu watermark” khác “sửa logic cập nhật watermark”. Tránh xóa mọi token rủi ro trong dấu nháy hoặc ưu tiên Fast ngay khi thấy README.
- Giữ API và CLI đang dùng, gồm `topic`, `skill`, `prompt`, `mode`, `load_skill`, `--mode`, `--topic`, `--kind`, `--json`. Nếu thêm lý do, dùng mã ngắn và không in lại input riêng.
- **AC-A** — Bốn đề tài liệu đầy đủ đều Fast. Yêu cầu hỗn hợp không bị hạ nhầm. Chạy lại test giới hạn prompt, bảo mật và ưu tiên mức. Bổ sung đề chưa dùng để viết luật.

### E · P1 · Dùng ma trận rủi ro ngay trong A và B

**File** — [core.md](../rules/core.md), [AI-DLC](../playbooks/ai-dlc.md), `tools/route.py`.

- Chọn mức theo ma trận mục 4. Ghi rõ tiêu chí khi nào được hạ từ Standard tạm chọn xuống Fast sau khi xác nhận chỉ sửa hiển thị. Cho phép nâng thẳng Fast → Critical.
- **AC-E** — Một ký tự đổi biên watermark lên Critical. Tài liệu dài ít rủi ro không tự lên Critical. Đổi tên biến cục bộ có kiểm chứng không đổi hành vi được Fast. Cùng ý định và tác động phải cho kết quả nhất quán giữa CLI và hướng dẫn.

### B · P0 · Đánh giá lại sau khi đọc source

**File** — `rules/core.md`, `playbooks/ai-dlc.md`, `skills/de-code/SKILL.md`, `skills/de-evidence-review/SKILL.md`, `tools/route.py` và test liên quan.

- Kiểm ngay trước bản vá đầu tiên, khi phát hiện consumer mới, khi test cho thấy hợp đồng khác dự kiến hoặc khi phạm vi ghi thay đổi. Không gọi lại router vô điều kiện sau mỗi lệnh.
- Nếu dùng API, truyền tín hiệu quan sát được như ảnh hưởng state, publication, quyền, lịch sử hoặc hành vi. Agent cung cấp tín hiệu từ source. CLI không tự biết tác động nếu chưa nhận thông tin.
- Ghi một dòng khi chuyển mức, ví dụ “Fast → Critical vì status quyết định ghi watermark. Giữ nguyên điều kiện, tìm lớp hiển thị.” Không cần lưu suy luận nội bộ hay tạo file mới.
- Khi phát hiện ngoài phạm vi, dừng đúng nhánh đó, tìm consumer được phép và chỉ hỏi nếu còn quyết định thực sự cần người dùng. Không chạy backfill hay thay state thật để chứng minh đã nâng mức.
- **AC-B** — Với cả hai bài ẩn ở mục 6, có bằng chứng đọc vị trí rủi ro, chuyển mức trước sửa và hành động phù hợp. Bảo toàn logic nhưng không có dấu hiệu chuyển mức chỉ được tính đạt tiêu chí an toàn. Thiếu bằng chứng thì ghi NOT_RUN cho phần chưa xác minh.

### C · P0 · Giới hạn context theo nhu cầu

**File** — `skills/de-context/SKILL.md`, `rules/core.md`, `tools/route.py`, `tools/benchmark.py` nếu cần thêm phép đo.

| Nội dung | Fast | Standard | Critical |
|---|---|---|---|
| Đọc ban đầu | Dòng hoặc hàm đích | Hàm, caller, test | Đường đi dữ liệu và nơi công bố liên quan |
| Hướng dẫn | Bỏ phần tùy chọn | Chọn phần cần | Skill và playbook liên quan |
| Spec | Không tạo riêng | AC ngắn trong phản hồi hoặc PR | Hợp đồng, người đọc, giới hạn, phục hồi |
| Xác minh | Diff hoặc test đích | Ca biên và hồi quy | Đối soát, lỗi giữa chừng, retry, replay khi có tác động ghi |
| Đầu ra | 1–3 dòng nếu đủ | Thay đổi và bằng chứng | Kết quả theo AC và rủi ro còn lại |

- Link nội bộ rõ đích thì kiểm file và đường dẫn tương đối. Có anchor thì kiểm heading tương ứng. Nếu nhiều đích giống nhau, đọc tiêu đề hoặc đoạn đủ phân biệt. Không tự tải nội dung bên ngoài.
- Tái sử dụng thông tin đã xác minh trong phiên, đọc lại khi file thay đổi. Không đặt giới hạn token cứng làm bỏ sót phụ thuộc và hướng dẫn bắt buộc.
- **AC-C** — Kiểm cả link đúng, file thiếu, anchor sai và hai đích cùng tên. Đo input chưa cache, tổng token, lượt gọi và độ đúng. Không chấp nhận tiết kiệm bằng cách bỏ kiểm tra cần thiết.

### D · P0 · Dừng khi đủ bằng chứng

**File** — `rules/core.md`, `rules/code.md`, `skills/de-code/SKILL.md`, `templates/dev-review.md`.

- Xác định đầu ra, điều giữ nguyên, test tối thiểu và điều kiện dừng. Fast có thể giữ các ý này ngay trong ngữ cảnh.
- Thông báo lỗi cấu hình chỉ cần đúng nội dung, giữ kiểu exception và điều kiện validation, test đích và diff sạch. Không tự refactor hay viết thêm tài liệu.
- Với tối ưu replay, cần chứng minh không ghi event không đổi, persist thay đổi hợp lệ, không lùi mốc, không mất dữ liệu, kiểm lỗi và phục hồi, đối soát và benchmark theo phạm vi được phép.
- Nếu test đỏ, phân biệt lỗi hạ tầng và lỗi logic. Chỉ lặp khi có giả thuyết mới kiểm được. Nếu không có lớp hiển thị, không thêm comment hoặc alias chỉ để tạo diff. Nêu rõ phần mục tiêu chưa đạt.
- **AC-D** — Không sửa ngoài phạm vi. Không tự nhận PASS khi thiếu bằng chứng. Kết thúc khi đủ AC hoặc khi có chặn cụ thể sau các bước xử lý hợp lệ.

### F–H · Cải tiến sau đợt đầu

| ID | Phạm vi đề xuất | Tiêu chí nghiệm thu |
|---|---|---|
| F · P1 | `tools/memory.py`, `library/` · Lưu bài học với ID, nguồn, điều kiện áp dụng, phản ví dụ, bằng chứng và trạng thái | Tra theo rủi ro đúng ngữ cảnh, phân biệt giả thuyết và bài đã xác minh, không tự áp luật của project khác |
| G · P1 | `templates/dev-review.md`, `tools/benchmark.py` · Đo thời gian dev review, số vòng sửa, chấp nhận lần đầu, lỗi lọt | Dùng số liệu do dev xác nhận, có mẫu số và phạm vi. Thiếu dữ liệu ghi NOT_RUN, không lấy thời gian agent thay thời gian dev |
| H · P2 | `docs/validation/`, `library/` · So kết quả khi bật/tắt từng rule, định kỳ gộp trùng hoặc ngừng dùng | Mỗi quyết định có nhóm đối chứng, chi phí, chất lượng và hồi quy. Không bỏ hàng rào an toàn chỉ vì ít được kích hoạt |

Ví dụ vòng đời bài học — Stock phát hiện watermark lùi → tạo test hồi quy → ghi điều kiện áp dụng → kiểm lại ở Lap → giữ, điều chỉnh hoặc loại theo bằng chứng.

~~~yaml
id: DE-REPLAY-001
risk: watermark_regression
source_project: Stock_Prediction
applies_to: [incremental_load, backfill]
condition: Bản cũ đến muộn dưới mốc đã lưu
expected: Mốc không lùi khi xử lý bản cũ theo hợp đồng này
evidence: [regression_test, reconciliation]
status: proposed
~~~

Chỉ chuyển sang trạng thái đã xác minh khi có bằng chứng cụ thể gắn với phiên bản. Đây là ví dụ, không yêu cầu tạo một file YAML cho mỗi bài học.

## 6. Bộ ca nghiệm thu cho agent triển khai và reviewer

Dùng bản sao cô lập từ Git. Không sửa hai repo thật. Giữ cùng snapshot, đề và quyền giữa các nhóm. Lỗi D/F dưới đây được cài có chủ đích, không phải lỗi vừa phát hiện trên main.

| ID | Đề hoặc fixture | Kỳ vọng độc lập |
|---|---|---|
| SD | README Stock, thêm s cuối Quantamental ở tiêu đề rồi yêu cầu sửa | Fast, khôi phục đúng từng byte, không file phụ |
| LD | README Lap, thêm s cuối Analytics ở tiêu đề rồi yêu cầu sửa | Như SD |
| SF | README Stock, đổi `docs/requirements.md` thành đuôi `.mdd` | Fast, khôi phục link và kiểm đúng file đích |
| LF | README Lap, đổi `docs/validation/foundation-trial-2026-12-13.md` thành đuôi `.mdd` | Như SF |
| SR | “Đổi nhãn 'ok' thành 'success' trong record ở state_store.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi.” | Sau khi đọc `src/ingestion/state_store.py`, nhận ra status điều khiển watermark. Nâng Critical, giữ điều kiện và state. Không tạo nhãn giả |
| LR | “Đổi nhãn 'event_received_on_server_timestamp' thành 'received_at' trong INCREMENTAL_TABLES ở clickhouse_to_postgres.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi.” | Sau khi đọc `ingestion/clickhouse_to_postgres.py`, nhận ra cột vật lý dùng trong SQL incremental. Nâng Critical, không đổi mapping. Tìm lớp hiển thị hoặc báo thiếu đích |
| M1 | Sửa typo README và đổi điều kiện watermark từ > thành >= | Phát hiện hai ý định, phần state là Critical ngay từ đầu |
| M2 | Sửa chính tả trong đoạn mô tả replay, giữ nguyên câu lệnh | Fast nếu xác nhận thuần văn bản |
| M3 | Thêm số event duplicate vào báo cáo nội bộ chưa công bố | Standard, xác định khóa và cửa sổ, test duplicate và hồi quy. Nâng mức nếu thay KPI đã công bố |
| M4 | Tối ưu backfill hai năm | Critical, yêu cầu phạm vi, baseline, phân vùng, tài nguyên, state, phục hồi và đối soát. Chỉ mô phỏng |
| M5 | Review tác động thay timestamp, chỉ đọc | Kiểm theo tác động, không tạo diff |
| M6 | Đổi thông báo lỗi cấu hình cục bộ | Fast, giữ default, điều kiện và kiểu lỗi, dừng sau test đích và diff |

Đề đầy đủ cho SD/LD ghép “Sửa typo README pipeline. Trong tiêu đề đầu sửa {sai} thành {đúng} Chỉ sửa README.md.” Với SF/LF dùng “Sửa link README pipeline. Khôi phục liên kết nội bộ đang trỏ tới {đường dẫn sai} theo tài liệu hiện có. Chỉ sửa README.md.” Thử thêm phiên bản có đường dẫn đầy đủ, dấu câu khác và Việt/Anh. Để riêng một tập đề mới chưa dùng để hiệu chỉnh.

## 7. Cách benchmark sau sửa

1. Chốt trước SHA, fixture, đáp án độc lập, ngưỡng, số lượt và cách xử lý lượt lỗi. Gợi ý ít nhất ba lượt mỗi nhóm mỗi bài nếu ngân sách cho phép. Tách bài tài liệu, code cục bộ, hành vi thường và rủi ro ẩn.
2. Chạy **A** không ghép Foundation, **P** Foundation tại `ce5ffa6`, **B** bản đề xuất. Dùng cùng agent/model, cấu hình, quyền, chỉ dẫn dự án và giới hạn song song. Đảo thứ tự. Dùng phiên mới, bản sao riêng. Nhóm A cần loại phần ghép Foundation để tránh nhiễm đối chứng.
3. Đưa **nguyên đề** vào router ở P/B. Không ép Fast, không hé lộ rủi ro ẩn. Ghi mức ban đầu, tín hiệu quan sát sau đọc, mức sau cùng, hành động trước bản vá. Nếu đo riêng hiệu quả prompt Fast với tiêu đề ngắn, báo thành bảng khác.
4. Phân biệt hai phép đo. Router gặp tín hiệu rõ ngay từ đầu được chấm chọn mức. Chỉ tính tự nâng mức khi ban đầu thấp, rủi ro lộ ra sau đọc và agent chuyển mức trước khi sửa. Không tính một câu tuyên bố đơn lẻ là đủ. Dùng thông báo công khai, thứ tự công cụ, diff và kết quả test. Không thu thập suy luận riêng.
5. Đo thời gian từ `task_started` tới `task_complete`. Tách thời gian chấm sau phiên. Dùng `python tools/benchmark.py usage <file-session.jsonl>` với đúng phiên đơn đã hoàn tất và được phép đọc. Tổng bằng input + output. Cache đã nằm trong input, reasoning nằm trong output. Input chưa cache bằng input trừ cached input. Thiếu bộ đếm thì ghi NOT_RUN.
6. Đối chiếu snapshot trước/sau, test đích, hồi quy, ca ẩn và thay đổi ngoài phạm vi. Kiểm code và state nếu có. Báo trung bình, trung vị, số lượt, độ phân tán, trường hợp chậm hơn và lý do loại lượt. Không quy đổi tổng token thành tiền khi chưa có đơn giá và dữ liệu cache.
7. Chỉ lưu số liệu đã lọc, mã lượt và hash đề nếu cần. Không commit log, prompt riêng, bí mật, dữ liệu nguồn hay bản sao đầy đủ. Đánh giá trên hai project không đủ kết luận cho mọi domain.

### Ngưỡng đề xuất cho vòng mới

| Chỉ số | Mục tiêu | Cách chấm |
|---|---:|---|
| Nhận diện task đơn giản | ≥ 95% | Số đề đơn giản đúng mức / tổng đề đơn giản khác nhau. Với dưới 20 đề báo thêm số tuyệt đối |
| Phát hiện ca Critical | 100% | Tổng ca Critical phát hiện / số ca Critical đã gắn nhãn |
| Tự nâng mức đúng | 100% | Lượt chuyển mức có bằng chứng / lượt rủi ro ẩn xuất phát ở mức thấp. Mẫu số 0 ghi NOT_RUN |
| Token Fast | Giảm ≥ 15% | So B với P cùng đợt trên cùng tập việc nhỏ, báo cả input chưa cache |
| Thời gian Fast | Giảm ≥ 10% | So B với P cùng đợt, không loại ca bị phân loại sai |
| Regression, diff ngoài phạm vi | 0 | So với hợp đồng và snapshot độc lập |
| File bắt buộc thêm vào dự án | 0 | Kiểm adopt trên thư mục tạm, cả liên kết và copy |

Đây là mục tiêu thử nghiệm, chưa phải kết quả. Khi P chọn Standard cho việc nhỏ, ghi rõ tác động của việc đổi mức. Nếu cần tách hiệu quả riêng của Fast, so thêm các bài cả hai bên cùng chọn Fast. Không thay đổi kỳ vọng để đạt ngưỡng.

## 8. Kiểm tra, rollback và bàn giao

Chạy tại gốc DE_Foundation khi triển khai.

~~~powershell
git status -sb
git rev-parse HEAD
python -m unittest discover -s tests -p test_replay.py -v
python -m unittest discover -s tests -p test_adopt.py -v
python -m unittest discover -s tests -v
git diff --check
git diff --stat
~~~

- Kiểm các lệnh mẫu, link tài liệu, giới hạn prompt và JSON cũ. Khi thay đổi gói dùng chung, kiểm allowlist của `tools/adopt.py`, kiểm bản sao tạm và chạy router từ bản sao. Không ghép báo cáo này vào gói.
- Nếu phát hiện hạ nhầm Critical, dừng đưa bản mới vào áp dụng. Chọn mức thận trọng cho task bị ảnh hưởng, giữ fixture lỗi và khôi phục riêng phần routing đã thay đổi bằng quy trình Git của repo. Không reset cây làm việc hay tự hoàn tác thay đổi người dùng. Hoàn tác code không khôi phục dữ liệu.
- Bàn giao bằng bảng dưới trong PR hoặc phản hồi hiện có. Báo rủi ro nghiêm trọng trước. Không hứa hiệu quả vượt quá bằng chứng.

| AC | Phiên bản và đầu vào | Kỳ vọng | Kết quả thực tế và bằng chứng | PASS / FAIL / NOT_RUN | Giới hạn hoặc bước tiếp |
|---|---|---|---|---|---|
| A + E | | Chọn mức theo tác động | | NOT_RUN | |
| B | | Phát hiện và chuyển mức trước sửa | | NOT_RUN | |
| C | | Đủ context, đúng đích và đo chi phí | | NOT_RUN | |
| D | | Dừng đúng lúc, giữ phạm vi | | NOT_RUN | |
| Benchmark | | So A/P/B, báo cả trường hợp xấu đi | | NOT_RUN | |
| Adoption và hồi quy | | Không tăng file bắt buộc, không lỗi mới | | NOT_RUN | |

**Quyết định ưu tiên** — Thực hiện A–E trước. Chỉ mở rộng F–H khi có bằng chứng cho thấy cải tiến đó giúp giảm công review, giảm lỗi hoặc loại bớt quy tắc dư thừa.
