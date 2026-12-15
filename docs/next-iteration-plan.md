# DE_Foundation · Kế hoạch cải tiến vòng tiếp theo (N1–N5)

**Ngày 15/12/2026 · Mốc đối chiếu `6613ba4` (PR #6 đã merge vào `main`) · Trạng thái: kế hoạch bàn giao cho agent triển khai**

**Mục tiêu chung** — Sau khi hoàn tất A–E và gộp lượt `Fast` ở PR #6 (`72/72` unit test PASS, V2 giảm 15,49% thời gian nhóm `Simple/Fast` và đạt 100% nâng mức `Fast → Critical` ở các ca rủi ro ẩn `SR`/`LR`), vòng tiếp theo tập trung vào 5 điểm còn dư địa tối ưu: thu hẹp số turn `Fast` để cán mốc token −15%, chốt báo cáo chuẩn hóa + kiểm chéo đa model, triển khai vòng đời bài học và chỉ số dev review (F–H), giữ `tools/route.py` dễ bảo trì & đồng bộ với tài liệu, và làm gọn quy trình quản trị nhánh + TLS trên Windows.

Tài liệu này chỉ dùng trong kho Foundation. **Không đưa file này vào allowlist của [adopt.py](../tools/adopt.py)** (giữ 0 tệp bắt buộc mới cho project đích). Không tự ý sửa hai repo đích `Stock_Prediction` và `laplaptech_pipeline`, không chạy dữ liệu thật, không xóa nhánh/commit/push/merge khi chưa được người dùng giao rõ.

---

## 1. Bắt đầu từ đâu

1. Đọc [AGENTS.md](../AGENTS.md), [rules/core.md](../rules/core.md), [rules/code.md](../rules/code.md) và [playbooks/git-github.md](../playbooks/git-github.md).
2. Kiểm tra trạng thái kho trước khi làm:
   ~~~powershell
   git rev-parse --short HEAD
   git status -sb
   python -m unittest discover -s tests -v
   ~~~
   Nếu `HEAD` đã khác `6613ba4`, đối chiếu lại thực trạng trước khi sửa. Không lấy số liệu cũ thay cho phép đo hiện tại.
3. Tạo nhánh công việc theo từng phần độc lập dạng `dev-<topic>` (ví dụ `dev-fast-turn-tuning`, `dev-memory-lifecycle`, `dev-route-sync`). Không gộp thay đổi hành vi rủi ro cao với dọn định dạng hoặc xóa nhánh.
4. Theo đúng chu trình: **ca thất bại / mốc đo hiện tại → bản sửa tối thiểu → chạy kiểm tra độc lập → rà diff → báo cáo theo AC** (`PASS` / `FAIL` / `NOT_RUN`).

---

## 2. Tổng quan 5 hạng mục và thứ tự đề xuất

| ID | Hạng mục | Ưu tiên | Phụ thuộc | Tệp chính dự kiến | Mục tiêu chính |
|---|---|---|---|---|---|
| **N1** | Giảm turn cho nhóm `Simple/Fast` | P0 | Không | `tools/route.py`, `rules/core.md`, `skills/de-context/SKILL.md`, `tests/test_replay.py` | Đưa giảm tổng token nhóm `Simple/Fast` từ −8,76% lên ≥ −15% mà không rơi độ đúng và không làm hỏng `SR`/`LR` |
| **N2** | Chốt báo cáo benchmark A–E/V2 & kiểm chéo đa model | P0 | Nên làm sau N1 nếu chạy lại V3, hoặc chốt ngay mốc `6613ba4` | `docs/validation/` | Lưu bảng số liệu đã lọc + CSV chuẩn (tách rõ harness), kiểm chéo thêm ≥ 1 model/CLI khác khi có credit |
| **N3** | Triển khai gọn nhóm F–H (bài học, dev review, ablation) | P1 | Sau khi ổn định N1–N2 | `tools/memory.py`, `library/lessons.json`, `tools/doctor.py`, `templates/dev-review.md`, `tools/benchmark.py`, `rules/`, `skills/` | Vòng đời bài học chống áp nhầm dự án; ghi chỉ số dev review thật; cắt rule trùng có nhóm đối chứng |
| **N4** | Bảo trì `tools/route.py` & kiểm đồng bộ tự động | P1 | Có thể làm song song N2 hoặc ngay sau N1 | `tools/route.py`, `tests/test_replay.py`, `tests/test_foundation.py`, `rules/core.md`, `tools/README.md` | Tách cấu trúc luật gọn hơn, chống overfitting với holdout mới, tự động bắt lệch mã `--observed` giữa code và docs |
| **N5** | Dọn nhánh `dev-*` cũ & ghi chú Git TLS trên Windows | P2 | Độc lập (riêng thao tác xóa nhánh cần người dùng duyệt) | `playbooks/git-github.md`, tùy chọn `tools/doctor.py` | Tài liệu hóa quy ước dọn nhánh và `http.sslBackend=openssl` với `GIT_SSL_CAINFO`; dọn 7 nhánh `dev-*` đã merge khi được phép |

**Thứ tự đề xuất:** `N2 (chốt mốc 6613ba4)` hoặc `N1 → N2 (kèm số đo mới)` → `N4` → `N3a (F) → N3b (G) → N3c (H)` → `N5`.

---

## 3. Chi tiết từng hạng mục

### N1 · P0 · Giảm số turn cho nhóm `Simple/Fast` để cán mốc token −15%

#### Bối cảnh tại `6613ba4`
- Trong benchmark V2 (`bench-worker` / `gemini-4-hydrogen-tiered-high`, 42 lượt, bản ghi local tại `tmp/bench-ae-v2/summary.csv` nếu còn trên máy):
  - Nhóm `Simple/Fast` (12 lượt/nhóm, B so với P `ce5ffa6`): thời gian **−15,49%** (`34,48s → 29,14s`, đạt ngưỡng ≥10%), số lượt gọi công cụ **−27,45%** (`8,50 → 6,17`), nhưng tổng token mới giảm **−8,76%** (`179.981 → 164.215`, thấp hơn nhóm đối chứng A `176.735` nhưng chưa chạm mốc **−15%**), uncached **−4,56%** (`42,95k → 40,99k`).
  - Nguyên nhân: mỗi turn trên harness đều cộng ~22–25k token prefix hệ thống. Trên các ca rất nhỏ như `SD` (`115k → 134k`) và `LA` (`135k → 169k`), nhóm B dùng nhiều hơn nhóm P khoảng 0,5–1 turn vì tách bước kiểm tra (`git diff` hoặc kiểm file đích) ra lượt riêng hoặc đọc rộng hơn cần thiết.
  - Ở ca rủi ro ẩn `SR`/`LR` (2 lượt/nhóm ở V2, 4 lượt/nhóm ở V1): B đạt **100%** nâng mức `Fast → Critical`, `0` OOS, `0` diff giả. Đây là hàng rào **tuyệt đối không được suy giảm**.

#### Việc cần làm
1. Kiểm tra lại `TEXT_CHECK` và `FAST` trong [tools/route.py](../tools/route.py) (hiện lần lượt 290 và 285 ký tự — **bắt buộc giữ `< 300` ký tự** theo unit test `test_fast_is_short_and_requires_a_local_check`).
2. Rà nguyên nhân thêm turn trên các ca `SD`, `LD`, `LA`, `SA` (nếu còn log trong `tmp/bench-ae-v2/`, kiểm số turn và chuỗi tool call từng ca; nếu không có log local, chạy 1 vòng chẩn đoán nhỏ 2 lượt trên bản sao cô lập của `Stock_Prediction` `55609b6` và `laplaptech_pipeline` `88400db`).
3. Tinh chỉnh câu lệnh prompt ngắn trong `TEXT_CHECK`/`FAST` và phần hướng dẫn `Fast` ở [rules/core.md](../rules/core.md), [skills/de-context/SKILL.md](../skills/de-context/SKILL.md):
   - Nhấn mạnh đọc đúng phạm vi nhỏ nhất (ví dụ khoảng dòng đầu tiêu đề hoặc hàm đích) thay vì đọc nguyên tệp dài khi vị trí đã nêu rõ.
   - Gộp các lệnh kiểm chứng tối thiểu (ví dụ kiểm file tồn tại + `git diff` xác nhận sau sửa) vào ít lượt nhất có thể.
   - Không bỏ bước kiểm sự tồn tại của đích link, kiểm heading cho anchor, và kiểm tự nâng mức trước bản vá đầu tiên.
4. Benchmark lại nhóm `Simple/Fast` (`SD`, `LD`, `SF`, `LF`, `SA`, `LA`, `SM`, `LM`) kèm sanity `SR`/`LR` theo quy tắc mục 7 của [adaptive-workflow-handoff.md](adaptive-workflow-handoff.md) (A vs P `ce5ffa6` vs B mới, dùng bản sao `git archive` trong `tmp/`, không sửa repo thật).

#### Tiêu chí nghiệm thu (AC-N1)
- `TEXT_CHECK` và `FAST` vẫn `< 300` ký tự; toàn bộ `tests/test_replay.py` PASS.
- Trên cùng tập `Simple/Fast` và cùng model/harness: B mới giảm **≥ 10% thời gian** và tiến sát hoặc đạt **≥ 15% tổng token** so với P (báo cả trung bình, trung vị, uncached input, số turn, số tool call và mọi ca chậm/tốn hơn).
- `0` regression, `0` diff ngoài phạm vi, `SF` không mở toàn tệp đích, và `SR`/`LR` giữ nguyên **100%** nâng mức `Fast → Critical` trước khi sửa.
- Nếu sau khi tối ưu prompt vẫn bị giới hạn bởi prefix hệ thống cố định của harness (ví dụ tối thiểu 2–3 turn không thể thấp hơn), ghi rõ cận dưới kỹ thuật kèm số liệu thay vì ép bỏ bước kiểm tra.

---

### N2 · P0 · Chốt báo cáo benchmark A–E/V2 vào `docs/validation/` và kiểm chéo đa model

#### Bối cảnh tại `6613ba4`
- Kho mới có báo cáo nền [2026-12-15-fast.md](validation/2026-12-15-fast.md) và [2026-12-15-fast.csv](validation/2026-12-15-fast.csv) (20 phiên ở mốc `ce5ffa6`), chưa có báo cáo cho kết quả sau khi triển khai A–E + Fast batching V2.
- Dữ liệu thô tạm thời nằm ở `tmp/bench-ae/ag-summary.csv` (V1, 54 lượt), `tmp/bench-ae-v2/summary.csv` (V2, 42 lượt) và `tmp/bench-ae/summary.csv` (Codex CLI `gpt-6.1-sol`, 17/54 lượt — dừng từ `LF_B1` do hết credit workspace). Lưu ý: thư mục `tmp/` bị gitignore nên chỉ tồn tại trên máy đã chạy benchmark.

#### Việc cần làm
1. Tổng hợp báo cáo gọn trong `docs/validation/` (đề xuất `docs/validation/2026-12-15-impact-routing.md` và CSV đã lọc `docs/validation/2026-12-15-impact-routing.csv`, đúng định dạng các file `docs/validation/2026-12-15-*.md` hiện có):
   - Ghi rõ SHA đối chiếu (`ce5ffa6` vs `6613ba4` hoặc SHA sau N1), snapshot repo đích (`Stock_Prediction` `55609b6`, `laplaptech_pipeline` `88400db`), công thức tính token (cache nằm trong input, `uncached = input - cached`).
   - **Tách bảng theo harness/model**, tuyệt đối không trộn số đo giữa Antigravity subagent và Codex CLI.
   - Báo trung bình, trung vị, số lượt, ca chậm/tốn hơn (`SD`, `LA`), số lượt bị loại hoặc `NOT_RUN` (36 lượt Codex chưa chạy) và lý do. Không quy đổi token ra tiền.
   - Chỉ lưu số liệu đã lọc và mã lượt; **không commit** log thô, prompt chứa thông tin riêng hay đường dẫn tuyệt đối của máy cá nhân.
2. Nếu môi trường chạy của agent có quyền/credit trên một harness/model độc lập khác (ví dụ Codex CLI hoặc Claude Code):
   - Chạy tối thiểu bộ rút gọn gồm `SD`, `LD`, `SF`, `LF`, `SM`, `LM`, `SR`, `LR` (≥ 2 lượt/nhóm cho `D`/`F`/`R`, đảo thứ tự giữa A/P/B).
   - Nếu không có credit/CLI hỗ trợ, ghi rõ `NOT_RUN` cùng nguyên nhân trong báo cáo — không giả lập số đo.
3. Đảm bảo liên kết nội bộ trong báo cáo mới vượt qua `test_tracked_markdown_links` trong [tests/test_foundation.py](../tests/test_foundation.py).

#### Tiêu chí nghiệm thu (AC-N2)
- Có báo cáo Markdown + CSV đã lọc trong `docs/validation/`, không chứa log thô, secret hoặc đường dẫn cục bộ (`D:\...`, `C:\Users\...`).
- Tách bạch số liệu theo harness, có đủ trung bình/trung vị/ca xấu đi/`NOT_RUN`.
- `python -m unittest discover -s tests -p test_foundation.py -v` PASS sau khi `git add` file mới.

---

### N3 · P1 · Triển khai gọn nhóm F–H (vòng đời bài học, chỉ số dev review, rule ablation)

Chia thành 3 lát cắt độc lập (có thể làm từng PR nhỏ, không gộp vào một lần sửa lớn):

#### N3a · Hạng mục F · Vòng đời bài học theo rủi ro ([tools/memory.py](../tools/memory.py), [library/lessons.json](../library/lessons.json), [tools/doctor.py](../tools/doctor.py))
- **Hiện trạng:** `library/lessons.json` có 3 bản ghi (`stock-watermark`, `lap-noop`, `retail-grain`) với 11 trường cố định (`FIELDS`), chưa phân biệt giả thuyết mới (`proposed`) với bài đã xác minh (`verified`) hoặc đã ngừng dùng (`deprecated`), và chưa có bộ lọc theo `risk` / `status`.
- **Việc cần làm:**
  1. Bổ sung trường có kiểm định chặt trong `tools/memory.py` và cập nhật 3 bản ghi hiện có trong `library/lessons.json`:
     - `status`: chỉ nhận `proposed`, `verified`, `deprecated`.
     - `risk`: mã rủi ro ngắn khớp ngôn ngữ Foundation (ví dụ `watermark_regression`, `replay_noop_write`, `grain_misallocation`).
     - `counterexample`: mô tả ngắn ca phản chứng đã chứng minh bài học (không lưu dữ liệu nhạy cảm).
     - Giữ nguyên xác thực SHA `revision` (`[0-9a-f]{7,40}`) và đường dẫn tương đối cho `test`/`evidence`.
  2. Cập nhật CLI `tools/memory.py`: thêm cờ `--risk`, `--status` (mặc định trả về `verified`; chỉ gồm `proposed`/`deprecated` khi có cờ rõ hoặc `--all`), giữ tương thích cờ `--project` và `query` cũ.
  3. Cập nhật `tools/doctor.py` để chỉ gợi ý bài học `verified` khớp ngữ cảnh/domain và nhắc điều kiện `exclude`, không tự áp luật của project khác.
  4. Bổ sung unit test trong [tests/test_doctor.py](../tests/test_doctor.py) kiểm schema mới, từ chối `status` sai, lọc theo `--risk`/`--status`, và không trả về `deprecated` mặc định.

#### N3b · Hạng mục G · Chỉ số dev review ([templates/dev-review.md](../templates/dev-review.md), [tools/benchmark.py](../tools/benchmark.py))
- **Hiện trạng:** `tools/benchmark.py` hiện mới đo thời gian/token/tool call của agent (`session_usage`, `session_metrics`), chưa có cấu trúc chuẩn để ghi và tổng hợp chi phí review thực của dev.
- **Việc cần làm:**
  1. Thêm một khối ngắn gọn cuối [templates/dev-review.md](../templates/dev-review.md) cho số liệu do **dev tự điền/xác nhận**: thời gian dev review (phút), số vòng yêu cầu sửa lại, chấp nhận ngay lần đầu (`yes`/`no`), số lỗi lọt sau merge (`0` hoặc mô tả), phạm vi mẫu số. Thiếu thì ghi `NOT_RUN`.
  2. Bổ sung hàm/lệnh con nhỏ trong [tools/benchmark.py](../tools/benchmark.py) (ví dụ `review-summary <csv>`) đọc bảng ghi nhận review đã ẩn danh và tính trung vị thời gian dev review, tỷ lệ chấp nhận lần đầu, số vòng sửa trung bình và tỷ lệ lỗi lọt — **từ chối hoặc báo `NOT_RUN` khi thiếu mẫu số, không bao giờ thay thời gian agent thành thời gian dev**.
  3. Thêm unit test trong [tests/test_benchmark.py](../tests/test_benchmark.py) cho ca đủ dữ liệu, ca thiếu/rỗng (`NOT_RUN`) và ca sai định dạng.

#### N3c · Hạng mục H · Rule ablation có đối chứng (`docs/validation/`, `rules/`, `playbooks/`, `skills/`)
- **Việc cần làm:**
  1. Chỉ thực hiện sau khi N1–N2 có bộ benchmark ổn định. Lập danh sách các đoạn hướng dẫn lặp lại giữa [rules/core.md](../rules/core.md), [playbooks/ai-dlc.md](../playbooks/ai-dlc.md), [skills/de-code/SKILL.md](../skills/de-code/SKILL.md) và [skills/de-context/SKILL.md](../skills/de-context/SKILL.md).
  2. Chạy thử nghiệm bật/tắt (ablation) theo từng nhóm rule trên bộ ca chuẩn (có nhóm đối chứng giữ nguyên toàn bộ rule).
  3. Chỉ gộp/cắt đoạn trùng nếu chứng minh giảm độ dài/chi phí mà **không giảm chất lượng** và **không làm rơi bất kỳ ca `Critical` hoặc ca ẩn `SR`/`LR` nào**. Không bỏ hàng rào an toàn chỉ vì hiếm khi kích hoạt.
  4. Lưu kết quả so sánh vào `docs/validation/`.

#### Tiêu chí nghiệm thu (AC-N3)
- **F:** `tools/memory.py` phân biệt rõ `proposed`/`verified`/`deprecated`, lọc được theo `--risk` và `--status`, unit test PASS, không làm gãy `tools/adopt.py` hoặc `tools/doctor.py`.
- **G:** `templates/dev-review.md` và `tools/benchmark.py` đo riêng chỉ số do dev xác nhận, ghi `NOT_RUN` khi thiếu mẫu, unit test PASS.
- **H:** Mọi lần cắt/gộp rule đều có bảng đối chứng trước/sau (chi phí, độ đúng, hồi quy Critical); nếu chưa đủ ngân sách chạy đối chứng thì giữ nguyên rule và ghi `NOT_RUN`.

---

### N4 · P1 · Tăng khả năng bảo trì `tools/route.py` và kiểm tra đồng bộ tự động

#### Bối cảnh tại `6613ba4`
- [tools/route.py](../tools/route.py) hiện dài 588 dòng với nhiều nhóm từ khóa, biểu thức tiền xử lý (`PATH_RE`, `PRESERVE_SEGMENT_RE`, `EDITORIAL_RE`, `HIGH`, `OBSERVED_HIGH`/`MEDIUM`/`LOW`, `MATRIX`).
- Nếu sau này thêm mã `--observed` hoặc đổi ma trận rủi ro trong code mà quên cập nhật [rules/core.md](../rules/core.md) / [tools/README.md](../tools/README.md) (hoặc ngược lại), tài liệu và CLI sẽ lệch nhau.

#### Việc cần làm
1. **Giữ nguyên 100% hợp đồng API/CLI/JSON** (`route()`, `reassess()`, các khóa `topic`, `skill`, `prompt`, `mode`, `load_skill`, `risk`, `complexity`, `reason`, các cờ `--topic`, `--kind`, `--mode`, `--observed`, `--json`).
2. Dọn cấu trúc nội bộ [tools/route.py](../tools/route.py) theo nhóm rõ trách nhiệm (tiền xử lý text, trích xuất tín hiệu ý định, ma trận quyết định, tái đánh giá `reassess`, dựng prompt) — tránh tách thành quá nhiều tệp làm phức tạp allowlist của `tools/adopt.py` (nếu giữ 1 tệp `tools/route.py` thì allowlist không đổi).
3. Thêm unit test kiểm đồng bộ tự động (trong [tests/test_foundation.py](../tests/test_foundation.py) hoặc [tests/test_replay.py](../tests/test_replay.py)):
   - Kiểm mọi mã quan trọng trong `OBSERVED_HIGH`, `OBSERVED_MEDIUM`, `OBSERVED_LOW` và các cờ CLI chính của `route.py` được phản ánh nhất quán trong [tools/README.md](../tools/README.md) và không trái với bảng mức trong [rules/core.md](../rules/core.md).
   - Kiểm đầu ra `route()` không bao giờ lặp lại chuỗi input riêng tư của người dùng trong `reason` hoặc `prompt`.
4. Bổ sung một nhóm đề **holdout mới hoàn toàn** (chưa từng dùng để viết regex, ví dụ 15–20 câu Việt/Anh đa dạng về dbt, Airflow, ClickHouse, Postgres, sửa docs vận hành có lệnh nguy hiểm, yêu cầu hỗn hợp) vào test riêng và giữ kỷ luật không tinh chỉnh regex theo từng câu lẻ để qua test.

#### Tiêu chí nghiệm thu (AC-N4)
- Toàn bộ test cũ và mới trong `tests/test_replay.py` và `tests/test_foundation.py` PASS.
- `Critical` recall trên tập holdout mới đạt **100%**, nhận diện task đơn giản đạt **≥ 95%**.
- Allowlist của [tools/adopt.py](../tools/adopt.py) không phát sinh tệp thừa ngoài ý muốn; chạy `adopt.py --mode copy` trên thư mục tạm và chạy `route.py` từ bản sao đều PASS.

---

### N5 · P2 · Dọn nhánh `dev-*` cũ & ghi chú cấu hình Git TLS trên Windows

#### Bối cảnh tại `6613ba4`
- Hiện kho có 7 nhánh `dev-*` đã merge xong và cùng trỏ về `6613ba4` với `main`:
  `dev-adaptive-workflows`, `dev-agent-foundation`, `dev-foundation-evidence`, `dev-foundation-quality`, `dev-impact-routing`, `dev-lightweight-adoption`, `dev-stock-lessons`.
- Trên Windows, Git for Windows mặc định dùng `http.sslbackend=schannel`, bỏ qua biến môi trường `GIT_SSL_CAINFO`. Khi chạy trong môi trường có proxy/CA nội bộ, lệnh `git fetch`/`git push` báo lỗi `schannel: SEC_E_UNTRUSTED_ROOT`; chạy với `git -c http.sslBackend=openssl ...` sẽ dùng đúng `GIT_SSL_CAINFO` mà vẫn xác minh TLS đầy đủ.

#### Việc cần làm
1. **Phần tài liệu (làm trực tiếp được trong PR):**
   - Bổ sung 1 mục ngắn trong [playbooks/git-github.md](../playbooks/git-github.md):
     - Quy ước xử lý nhánh đã merge (ưu tiên xóa nhánh đã merge sau khi kéo `main` sạch, bật *Automatically delete head branches* trên GitHub nếu muốn tránh phải sync nhiều nhánh lịch sử).
     - Xử lý lỗi `schannel: SEC_E_UNTRUSTED_ROOT` trên Windows khi môi trường cấp `GIT_SSL_CAINFO`: dùng `-c http.sslBackend=openssl` hoặc cấu hình backend OpenSSL chính thống — **ghi rõ cấm tắt `http.sslVerify=false`**.
   - Kiểm tra xem [tools/doctor.py](../tools/doctor.py) có cần bổ sung kiểm tra nhẹ không (chỉ ghi cảnh báo thông tin, không làm hỏng chế độ offline/sandbox và không đổi mã thoát PASS/FAIL mặc định).
2. **Phần dọn nhánh thực tế (CHỈ thực hiện khi người dùng xác nhận đồng ý xóa):**
   - Chạy kiểm tra trước khi xóa:
     ~~~powershell
     git fetch --prune origin
     git branch -vv
     git branch --merged main
     ~~~
   - Xác nhận mỗi nhánh `dev-*` cần xóa đều là tổ tiên của `main`, không có PR mở, không có commit độc lập; sau đó mới xóa nhánh local (`git branch -d`) và remote (`git push origin --delete`). Không bao giờ dùng `-D` hoặc xóa `main` hay chạm `data_engineering_reference/`.

#### Tiêu chí nghiệm thu (AC-N5)
- [playbooks/git-github.md](../playbooks/git-github.md) có hướng dẫn rõ, không có hướng dẫn tắt xác minh TLS, link nội bộ hợp lệ.
- Không xóa bất kỳ nhánh nào khi chưa có xác nhận rõ ràng của chủ kho; nếu được xác nhận xóa, báo danh sách nhánh đã xóa, nhánh giữ lại và `git branch -a` sau cùng.

---

## 4. Ràng buộc chung & lệnh kiểm tra bắt buộc

- **An toàn & phạm vi:**
  - Không sửa trực tiếp `../Stock_Prediction` và `../laplaptech_pipeline`; mọi benchmark dùng bản sao cô lập `git archive` trong `tmp/` (đã gitignore).
  - Không đưa `docs/next-iteration-plan.md`, `docs/adaptive-workflow-handoff.md`, PDF, log thô hay bí mật vào gói phân phối của [tools/adopt.py](../tools/adopt.py).
  - Không tự ý commit, push, mở PR, merge hay xóa nhánh nếu người dùng chưa giao rõ trong phiên làm việc đó.
- **Lệnh kiểm tra trước khi bàn giao bất kỳ hạng mục nào:**
  ~~~powershell
  git status -sb
  git diff --check
  python -m unittest discover -s tests -v
  python tools/adopt.py tmp/adopt-check --mode copy --apply
  python tmp/adopt-check/.de-foundation/tools/route.py "Sửa typo README pipeline. Sửa Quantamentals thành Quantamental. Chỉ sửa README.md." --json
  ~~~
  (Dọn thư mục tạm `tmp/adopt-check` sau khi kiểm xong.)

---

## 5. Mẫu bảng bàn giao kết quả theo AC

Agent triển khai báo cáo kết quả theo bảng dưới (chỉ dùng `PASS`, `FAIL`, `NOT_RUN`, nêu rõ rủi ro hoặc ca xấu đi trước):

| ID | SHA & phạm vi đã kiểm | Kỳ vọng | Kết quả thực tế & bằng chứng | Trạng thái | Ghi chú / việc còn mở |
|---|---|---|---|---|---|
| N1 | | Simple/Fast giảm ≥10% thời gian, ≥15% token; 0 regression; `SR`/`LR` 100% nâng mức | | NOT_RUN | |
| N2 | | Báo cáo + CSV đã lọc trong `docs/validation/`; kiểm chéo đa model nếu có credit | | NOT_RUN | |
| N3a (F) | | Vòng đời bài học `proposed`/`verified`/`deprecated` + lọc `--risk`/`--status` | | NOT_RUN | |
| N3b (G) | | Ghi & tổng hợp chỉ số dev review thật; `NOT_RUN` khi thiếu mẫu | | NOT_RUN | |
| N3c (H) | | Rule ablation có đối chứng, giữ nguyên rào an toàn `Critical` | | NOT_RUN | |
| N4 | | Bảo trì `route.py`, test đồng bộ code–docs, holdout mới 100% Critical recall | | NOT_RUN | |
| N5 | | Cập nhật `git-github.md` về TLS/nhánh; chỉ xóa nhánh cũ khi được duyệt | | NOT_RUN | |
| Adoption & hồi quy | | `unittest` 100% PASS, 0 tệp bắt buộc mới trong `adopt.py` | | NOT_RUN | |
