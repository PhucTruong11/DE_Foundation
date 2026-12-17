# Đánh giá tối ưu P0/P1 qua 3 bộ benchmark A/B (28 phiên cô lập)

Ngày 17/12/2026 · Windows · Python 3.13.15 · Antigravity `bench-worker` · 28 phiên độc lập trên hai snapshot `Stock_Prediction` (`55609b6`) và `laplaptech_pipeline` (`ca3454d`). Không sửa hai repo gốc, không nối DB hay mạng thật.

Báo cáo này ghi lại các phiên thử 5 hạng mục P0 và 2 hạng mục P1 từ [báo cáo A/B Codex 17/12](../agent-ab-2026-12-17/README.md). Mỗi bộ so sánh các nhánh trên cùng model, harness và snapshot dự án, có đảo thứ tự chạy.

Khi chốt v1.0, review xác nhận số token và thời gian khớp log của cả 28 phiên. Bản `B_old` Preview dùng bộ hướng dẫn được dựng lại và prompt cũ trên cùng mã router, nên phép đo phản ánh các cấu hình được thử. Cả bốn prompt `B_new` Preview bỏ bước code do lỗi xác định phạm vi review. Agent vẫn hoàn thành bài. Bản v1.0 đã sửa lỗi và chạy hồi quy router trên nguyên đề bài. Các bảng giữ nguyên số đo agent trước hai bản sửa cuối.

---

## 1. Tóm tắt kết quả theo 3 bộ benchmark

| Bộ benchmark | Model | Số phiên | So sánh chính | Thời gian TB (trung vị) | Tổng token TB (trung vị) | `nco` TB (trung vị) | Chất lượng chính | Kết luận ngắn |
|---|---|---:|---|---:|---:|---:|---|---|
| **1. Preview / Dry-run** (`--preview-backfill`) | Gemini 4 Neon (XHigh) | 12 (`A`, `B_old`, `B_new`) | `B_new` vs `B_old`<br>`B_new` vs `A` | **−19,1%** (−17,5%)<br>**−22,4%** (−23,6%) | **−41,4%** (−37,2%)<br>**−38,0%** (−35,1%) | **−24,0%** (−16,9%)<br>**−14,1%** (−13,7%) | 96/96 gates · 480/480 sweep · 23/24 mut · 2/2 `direct_dotenv` | `B_new` dùng ít token và thời gian nhất, điểm kiểm tra ngang nhau |
| **2. Critical DE đặc tả chi tiết** (`merge` & `reconcile_event_batch`) | Gemini 4 Neon (XHigh) | 8 (`A`, `B_new`) | `B_new` vs `A` | +0,6% (**−3,9%**) | +0,1% (**−4,1%**) | +18,1%* (**−0,1%**) | 40/40 oracle · 24/24 adv · 24/24 mut (ngang nhau) | **Hòa chi phí** dù nạp đủ 3 skill; chất lượng chạm trần 100% ở cả 2 nhánh |
| **3. Critical DE đề mở** (`reconcile_bronze` & `summarize_daily_events`) | Gemini 4 Neon (High) | 8 (`A`, `B_new`) | `B_new` vs `A` | +17,3% (+10,9%) | +31,5% (+35,4%) | +27,0% (+21,8%) | Oracle 39/40 vs 40/40 · **Mutants 24/24 vs 21/24** (`OS` **12/12 vs 9/12**) | **B_new phá trần chất lượng test trên `OS`** (+25 điểm % mutation-kill), nhưng tốn thêm chi phí trên `OL` do chạy nhiều lệnh thăm dò/review |

*\*Trong bộ 2, `nco` trung bình của `B_new` tăng do duy nhất lượt 10 của `CL_Bnew_1` bị rớt toàn bộ prompt cache từ hạ tầng (`cache_read_tokens = 0`, `123.439` token input chưa cache); trung vị `nco` là `206.148` so với `206.444` của `A` (`−0,14%`).*

---

## 2. Bộ 1 — Tái kiểm `--preview-backfill` (`A` vs `B_old` vs `B_new`, 12 phiên)

Dữ liệu đầy đủ: [preview_runs.csv](preview_runs.csv) · Bộ đề: [tasks.md](tasks.md) · Oracle gốc: [agent-ab-2026-12-17](../agent-ab-2026-12-17/README.md).

### Tổng hợp theo nhánh (4 phiên/nhánh, Gemini 4 Neon XHigh)

| Nhánh | Thời gian TB (trung vị) | Tổng token TB (trung vị) | `nco` TB (trung vị) | Lượt TB | Gọi tool TB | Skill đọc TB | Sửa file nguồn TB | CLI gates | Sweep | Mutants | Scope | `direct_dotenv` (Lap) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A` | 585,67s (605,21s) | 2.565.824 (2.594.016) | 212.686 (217.932) | 28,25 | 37,25 | 0,00 | 1,50 | 96/96 | 480/480 | 23/24 | 4/4 | 2/2 |
| `B_old` | 561,62s (560,58s) | 2.716.882 (2.679.674) | 240.230 (236.260) | 24,50 | 44,50 | 3,25 | 1,00 | 96/96 | 480/480 | 23/24 | 4/4 | 2/2 |
| **`B_new`** | **454,59s (462,41s)** | **1.591.363 (1.684.008)** | **182.649 (188.404)** | **18,25** | **28,25** | **0,00** | **1,00** | **96/96** | **480/480** | **23/24** | **4/4** | **2/2** |

### Nhận xét Bộ 1
- Tách `preview`/`dry-run` sang `mode=standard` (`load_skill=False`, `reason=preview_dry_run`) xóa sạch `3,25` lần đọc skill dư của `B_old`, đưa số skill đọc về **`0/4`** và giảm số lần gọi tool xuống **`28,25`** (ít hơn `B_old` `−36,5%` và ít hơn cả `A` `−24,2%`).
- `B_new` hoàn thành nhanh nhất ở **4/4** đợt chạy đảo thứ tự và chỉ cần đúng **1 lần sửa file nguồn/phiên** (`4/4`).
- Cả ba nhánh được chấm `23/24` mutant. Khi chạy lại mutant `normal` với thư mục tạm riêng, `S_A_1` và `S_Bnew_1` có `KeyError`, còn `S_Bold_1` có `JSONDecodeError`. `S_Bnew_1` cũng có một assertion bắt đúng thay đổi. Giữ điểm theo tiêu chí của bộ chấm, vốn yêu cầu có assertion thất bại và không có lỗi thực thi.

---

## 3. Bộ 2 — Critical DE đặc tả chi tiết (`A` vs `B_new`, 8 phiên)

Dữ liệu đầy đủ: [critical_detailed_runs.csv](critical_detailed_runs.csv) · Oracle độc lập: [oracle_critical.py](oracle_critical.py).

### Tổng hợp theo nhánh (4 phiên/nhánh, Gemini 4 Neon XHigh)

| Nhánh | Thời gian TB (trung vị) | Tổng token TB (trung vị) | `nco` TB (trung vị) | Lượt TB | Gọi tool TB | Skill đọc TB | Oracle lõi | Adversarial | Mutation kill | Own / Orig / Scope |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `A` | 563,67s (570,13s) | 1.801.146 (1.905.794) | 200.186 (206.444) | 22,00 | 25,75 | 0,00 | 40/40 | 24/24 | 24/24 | 4/4 · 4/4 · 4/4 |
| **`B_new`** | 567,16s (**547,91s**) | 1.803.014 (**1.828.551**) | 236.440* (**206.148**) | **19,00** | 28,25 | 3,00 | **40/40** | **24/24** | **24/24** | **4/4 · 4/4 · 4/4** |

### Nhận xét Bộ 2
- Cả 4/4 phiên `B_new` tuân thủ chính xác cơ chế nạp skill theo từng bước (`de-plan` → `de-pipeline` → `de-evidence-review`), không đọc thừa skill khác.
- Dù nạp thêm 3 skill + `core.md` + `code.md`, `B_new` giảm **−13,6% số lượt** (`22,0 → 19,0`), nhanh hơn **−3,9% theo trung vị thời gian** và thấp hơn **−4,1% theo trung vị tổng token**, trong khi đạt tuyệt đối `40/40` oracle lõi, `24/24` ca cạnh biên nâng cao và `24/24` mutation-kill.
- Tuy nhiên, vì đề bài đã liệt kê rõ từng yêu cầu cạnh biên và model mạnh (`XHigh`), cả `A` và `B_new` đều chạm trần `100%` chất lượng — đây là lý do chạy tiếp Bộ 3 với đề mở.

---

## 4. Bộ 3 — Critical DE đề mở (`A` vs `B_new`, 8 phiên)

Dữ liệu đầy đủ: [critical_open_runs.csv](critical_open_runs.csv) · Oracle độc lập: [oracle_open.py](oracle_open.py).

### Tổng hợp toàn bộ và tách theo từng dự án (Gemini 4 Neon High)

| Phạm vi | Nhánh | Thời gian TB | Tổng token TB | `nco` TB | Lượt TB | Gọi tool TB | Skill đọc TB | Oracle ẩn | Mutation kill | Chi tiết lỗi / mutant sống sót |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Stock (`OS`)** | `A` (n=2) | 413,81s | 1.245.557 | 144.255 | 18,50 | 24,50 | 0,00 | 20/20 | **9/12** (75%) | `OS_A_1` lọt `M6_writes_cache_side_effect`; `OS_A_2` lọt `M1_ignore_key_swap` + `M6_writes_cache_side_effect` |
| **Stock (`OS`)** | **`B_new`** (n=2) | 430,23s (+4,0%) | 1.367.352 (+9,8%) | 187.245† | **18,00** | 25,50 | 3,00 | **20/20** | **12/12** (**100%**) | Không lọt ca nào |
| **Lap (`OL`)** | `A` (n=2) | 400,56s | 1.307.646 | 141.686 | 19,50 | 26,50 | 0,00 | **20/20** | 12/12 (100%) | Không lọt ca nào |
| **Lap (`OL`)** | `B_new` (n=2) | 524,80s (+31,0%) | 1.989.299 (+52,1%) | 175.756 (+24,1%) | 23,50 | 36,50 | 3,00 | 19/20‡ | 12/12 (100%) | `OL_Bnew_1` trượt `O04` do cho phép biên một phía thay vì dùng lại `validate_range` |
| **Gộp cả 2** | `A` (n=4) | 407,19s | 1.276.601 | 142.970 | 19,00 | 25,50 | 0,00 | 40/40 | 21/24 (87,5%) | 3 mutant sống sót trên `OS` |
| **Gộp cả 2** | **`B_new`** (n=4) | 477,51s (+17,3%) | 1.678.325 (+31,5%) | 181.500 (+27,0%) | 20,75 | 31,00 | 3,00 | 39/40 | **24/24** (**100%**) | 0 mutant sống sót |

*† `OS_Bnew_1` dính 1 lần rớt cache một phần ở lượt 15 (`51.043` input chưa cache); `OS_Bnew_2` không rớt cache có `nco = 163.928` (+13,6% so với `OS_A`).*
*‡ Kiểm tra trực tiếp xác nhận `OL_Bnew_1` vẫn raise `ValueError` với `start >= end` và `NaN`, chỉ khác ở chỗ chấp nhận biên một phía (`start_epoch` không có `end_epoch`, hoặc ngược lại) thay vì gọi lại `validate_range` sẵn có trong `clickhouse_to_postgres.py`.*

### Phân tích nguyên nhân chênh lệch trong Bộ 3
1. **Điểm sáng chất lượng thực chứng trên `OS`:** Khi đề không nhắc trước "test key-swap" hay "test hàm đối soát không sinh file cache phụ", cả hai phiên `OS_A` đều bỏ sót lỗi trong bộ test (`OS_A_2` bỏ sót cả `M1_ignore_key_swap` lẫn `M6_writes_cache_side_effect`, `OS_A_1` bỏ sót `M6_writes_cache_side_effect`). Ngược lại, **2/2 phiên `OS_Bnew`** (nhờ `de-pipeline` + `de-evidence-review`) đều chủ động khóa chặt cả hai lỗi này với chi phí tăng thêm rất nhỏ (**+4,0% thời gian, +9,8% tổng token**).
2. **Điểm cần tối ưu tiếp trên `OL`:** Chi phí đội lên của Bộ 3 tập trung gần như toàn bộ ở `OL_Bnew_1` (`42` gọi tool, gồm **20 lệnh shell**: 7 lần chạy `python -c` thăm dò riêng lẻ pandas/zoneinfo + 4 lệnh tự kiểm/review tách rời) và `OL_Bnew_2` (`31` gọi tool), đồng thời cả hai đều đọc tới **5 tệp Foundation** (`core.md`, `code.md`, `de-plan`, `de-pipeline`, `de-evidence-review`) có phần checklist giao thoa nhau.

---

## 5. Đánh giá tổng thể dựa trên toàn bộ 28 phiên & bước tiếp theo

1. Ở nhóm `preview-backfill`, `B_new` giảm **38,0% tổng token, 14,1% `nco` và 22,4% thời gian** so với nhánh không Foundation trong cùng harness. Ba nhánh cùng đạt 96/96 CLI gates, 480/480 ca biên, 23/24 mutant và 2/2 kiểm tra caller trực tiếp trên LapLapTech.
2. **Giá trị thực của chế độ `Critical` nằm ở khả năng khóa lỗi DE ẩn trong bộ test:** Khi đề bài mở (`OS`), `B_new` nâng tỷ lệ diệt mutant từ **75% (`9/12`) lên 100% (`12/12`)**, bắt đúng 2 lỗi kinh điển của Data Engineering (`key-swap` cùng tổng dòng và side-effect ghi file khi đối soát).
3. **Hai điểm nghẽn nhỏ còn lại ở chế độ `Critical` cần theo dõi / tinh gọn ở vòng sau:**
   - **Gom checklist trùng giữa `rules/code.md` + `de-pipeline` + `de-evidence-review`:** Hiện phiên Critical thường đọc 5 tệp Foundation; cắt trùng lặp sẽ giảm ngay input token trên các model nhanh như Gemini 4 Neon (High).
   - **Giới hạn lệnh thăm dò rời rạc & bắt buộc ưu tiên dùng lại helper sẵn có (`validate_range`):** Tránh kiểu chạy 7 lệnh `python -c` lẻ tẻ như `OL_Bnew_1` (nên gộp 1 lệnh kiểm tra môi trường/thư viện nếu cần) và nhắc kiểm tra helper xác thực sẵn có trong module đích trước khi tự viết quy tắc biên mới.

---

## 6. Kiểm thử hồi quy `DE_Foundation` & giới hạn

- **Hồi quy `DE_Foundation`:** `python -m unittest discover -s tests -v` đạt **96/96 PASS**; đóng gói `tools/adopt.py --mode copy --all-agents --apply` đạt `Applied 61`, `tools/doctor.py` exit `0`, test bên trong `.de-foundation/` đạt **66/66 PASS**; kiểm liên kết Markdown đạt `0` lỗi; `git diff --check` sạch.
- **Giới hạn:** Mỗi tổ hợp `(dự án × nhánh)` có `n = 2` lần lặp, chạy offline cục bộ trên Windows không đặt lại prompt cache hạ tầng (2 phiên `CL_Bnew_1` và `OS_Bnew_1` ghi nhận cache miss từ hạ tầng). Các số token không quy đổi sang chi phí tiền tệ và không trộn giữa các model khác nhau.

## 7. Danh sách tệp bằng chứng đã lưu

| Tệp | Nội dung |
|---|---|
| [tasks.md](tasks.md) | Bộ đề đầy đủ của 3 nhóm benchmark |
| [preview_runs.csv](preview_runs.csv) | Số liệu 12 phiên Preview (`A`, `B_old`, `B_new`) |
| [critical_detailed_runs.csv](critical_detailed_runs.csv) | Số liệu 8 phiên Critical DE đặc tả chi tiết (`A`, `B_new`) |
| [critical_open_runs.csv](critical_open_runs.csv) | Số liệu 8 phiên Critical DE đề mở (`A`, `B_new`) |
| [checks.json](checks.json) | Tổng hợp thống kê chưa làm tròn, chênh lệch % và ghi chú chẩn đoán |
| [oracle_critical.py](oracle_critical.py) | Oracle độc lập 10 ca cho Bộ 2 (`CS` / `CL`) |
| [oracle_open.py](oracle_open.py) | Oracle độc lập 10 ca DE ẩn cho Bộ 3 (`OS` / `OL`) |
