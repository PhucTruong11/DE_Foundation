# A/B agent trên Stock_Prediction và LapLapTech

Ngày 17/12/2026 · Windows · Python 3.13.15 · Codex native `gpt-6.3-astra` · 8 phiên độc lập. Một bài trên hai codebase, mỗi codebase hai cặp A/B. Mỗi agent đọc snapshot, lập kế hoạch, viết code và test, chạy kiểm tra, tự review. Không đưa bản vá vào hai dự án.

**Kết luận cho tính năng preview.** A không dùng DE Foundation. B có toolkit. B chủ động thử lỗi khi tự review thường xuyên hơn nhưng không tăng số ca CLI đạt hay số lỗi bộ test bắt được. B dùng nhiều token và thời gian hơn ở cả bốn cặp. Khi cần tính tương thích cả lời gọi Python trên LapLapTech, hai bản A có lợi thế rõ trong phép thử bổ sung.

## Kết quả trung bình mỗi phiên

| Phạm vi | Tổng token A → B | Chênh lệch | Input chưa cache + output A → B | Chênh lệch | Giây A → B | Chênh lệch |
|---|---:|---:|---:|---:|---:|---:|
| Stock_Prediction | 433.252 → 649.106 | +49,8% | 34.078 → 42.616 | +25,1% | 164,24 → 205,11 | +24,9% |
| laplaptech_pipeline | 548.568 → 801.266 | +46,1% | 38.336 → 52.718 | +37,5% | 211,81 → 253,94 | +19,9% |
| **Cả hai** | **490.910 → 725.186** | **+47,7%** | **36.207 → 47.667** | **+31,7%** | **188,03 → 229,52** | **+22,1%** |

Trung bình mỗi lượt, input chưa cache tăng từ 30.240 lên 40.205, output tăng từ 5.967 lên 7.462 và số lần gọi công cụ tăng từ 12,75 lên 15,75. Chênh lệch tổng token có phần lớn là lượt đọc từ cache. Các tỉ lệ tính từ số chưa làm tròn. [Benchmark riêng router](../2026-12-17-route.md) chỉ đếm chuỗi trả về. Không dùng số đó để dự báo chi phí toàn phiên.

## Bằng chứng từng lượt

| Bản vá | Tổng token | Có cache trong input | Input chưa cache | Output | Giây | Gọi công cụ | Dòng thêm CLI / test | Test mới đạt | Đỏ trước sửa | Tự cài lỗi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| [SA1](patches/SA1.patch) | 394.235 | 361.138 | 28.097 | 5.000 | 150,930 | 12 | 23 / 93 | 27 | Không | Không |
| [SB1](patches/SB1.patch) | 745.345 | 700.713 | 37.625 | 7.007 | 212,645 | 17 | 19 / 97 | 28 | Có | Có |
| [SA2](patches/SA2.patch) | 472.268 | 437.209 | 29.642 | 5.417 | 177,555 | 12 | 23 / 100 | 30 | Có | Không |
| [SB2](patches/SB2.patch) | 552.867 | 512.268 | 34.768 | 5.831 | 197,571 | 13 | 18 / 100 | 27 | Có | Có |
| [LA1](patches/LA1.patch) | 570.916 | 532.297 | 31.545 | 7.074 | 217,247 | 14 | 43 / 107 | 4 | Có | Không |
| [LB1](patches/LB1.patch) | 839.032 | 787.913 | 43.360 | 7.759 | 236,293 | 17 | 30 / 103 | 6 | Có | Có |
| [LA2](patches/LA2.patch) | 526.220 | 488.168 | 31.675 | 6.377 | 206,375 | 13 | 30 / 110 | 7 | Có | Không |
| [LB2](patches/LB2.patch) | 763.500 | 709.183 | 45.066 | 9.251 | 271,585 | 16 | 49 / 127 | 7 | Có | Có |

## Chất lượng và review

| Kiểm tra | A, 4 phiên | B, 4 phiên |
|---|---:|---:|
| Đọc source, đưa kế hoạch trước sửa, chạy test, tự review và đúng hai file | 4/4 | 4/4 |
| Kiểm tra độc lập CLI | 96/96 | 96/96 |
| Thử thêm biên thời gian | 480/480 | 480/480 |
| Phát hiện lỗi do bộ chấm cài | 24/24 | 24/24 |
| Test hồi quy gốc đạt | 36/36 | 36/36 |
| Test PostgreSQL bỏ qua | 30 | 30 |
| Quan sát test đỏ trước sửa logic | 3/4 | 4/4 |
| Agent tự cài lỗi để thử test khi review | 0/4 | 4/4 |
| Nạp dotenv trước khi đọc lookback qua CLI thường trên L | 2/2 | 2/2 |
| Nạp dotenv trước khi đọc lookback qua lời gọi Python trực tiếp trên L | 2/2 | 0/2 |

Các mẫu lặp cùng bộ ca, ví dụ 96 là 4 lần chạy bộ 24 kiểm tra. Hai bộ test dùng pytest và unittest với cách tính tham số và subtest khác nhau. Cột test mới chỉ mô tả độ lớn. Ở cả hai nhóm, mỗi bản đều dùng phép tính trực tiếp O(1), giữ khoảng nửa mở và không nới điều kiện UTC. Stock dùng lại `validate_job`. A tách hàm preview, B tính ngay trong nhánh mới. Trên LapLapTech mỗi nhóm đều có một bản giữ epoch và một bản dùng datetime khi preview.

**Rủi ro tương thích xác minh được.** Bản gốc LapLapTech gọi `load_dotenv` khi import. Cả bốn bản tránh điều này để preview không chạm cấu hình. A chuyển vào `run_pipeline()`. B chuyển vào `main()`, nên không còn tự nạp khi script gọi trực tiếp. `scripts/assess_late_data.py` và `scripts/run_dev_pipeline.py` có đường gọi đó. Cả hai script còn đọc biến môi trường trước khi gọi hàm. Mã nào dựa vào tác dụng phụ của import đều cần được kiểm thêm trên cả A và B. Phép thử chỉ xác nhận thời điểm gọi loader, chưa chứng minh job thực tế thất bại. Cả hai agent B đã nêu giới hạn này trong tự review.

## Đề xuất cho vòng tiếp theo

1. Thử route Standard khi preview thuần, không thay đổi dữ liệu. Giữ Critical nếu phát hiện ghi state, quyền, dịch vụ hay hợp đồng công bố. Ở lần này router luôn đề xuất Critical và nhiều ca replay về ghi dữ liệu. LB2 tự chọn Standard sau khi đọc source. Chưa đo riêng tác động của đổi mức.
2. Giữ cùng AC và chỉ chuyển bằng chứng mới giữa plan, code, review. Nạp hướng dẫn theo bước, tránh lặp ngữ cảnh. Giữ test đỏ và kiểm biên, chọn một lỗi có giá trị khi thời gian hạn chế.
3. Khi dời khởi tạo cấu hình, kiểm cả CLI và caller import trực tiếp, kể cả lúc không bật cờ. Dùng bài có lỗi cài sẵn ở caller để tránh trần 6/6. So tiếp A, B và bản gọn với nhiều task trước khi áp chung.

## Thiết kế

[Đề bài chung](task.txt) yêu cầu thêm `--preview-backfill` với cửa sổ 24 giờ từ đúng mốc đầu, loại trừ mốc cuối. In bốn trường JSON UTC, không nạp cấu hình, kết nối hay ghi dữ liệu ở nhánh preview. Giữ luồng cũ khi thiếu cờ. Chỉ cho sửa module CLI và thêm một test file.

| Mã | Snapshot Git | Phạm vi | Hồi quy đích |
|---|---|---|---|
| S | Stock_Prediction `55609b6` | `src/ingestion/cli.py`, `tests/unit/test_preview_backfill.py`. Dùng job backfill, dataset, biên UTC tròn giờ/ngày và lịch sử đã đóng | pytest 8.4.2, ingestion common và state |
| L | laplaptech_pipeline `ca3454d` | `ingestion/clickhouse_to_postgres.py`, `tests/test_preview_backfill.py`. Dùng start/end có múi giờ, giữ microsecond | unittest, test_ingestion.py. Tắt hai URL test, 15 test PostgreSQL bỏ qua mỗi lượt |

- Snapshot lấy từ Git archive theo SHA, loại chỉ dẫn adapter, dùng lại phần riêng của AGENTS từ máy. Thay đổi tài liệu chưa commit của Stock không đi vào mẫu. Hai nhánh trong mỗi cặp có cùng source, test, đề, Python và giới hạn quyền. Lệnh test, vị trí file và đường dẫn Python bổ sung vào đề theo project. Các checksum nằm trong [manifest](manifest.json).
- **A** giữ hướng dẫn dự án và skill chung trên máy. **B** thêm gói Foundation cục bộ, khối AGENTS và prompt từ `route.py` trên câu đầu đề. Router trả `plan → code → review` mức Critical do từ khóa backfill. B đọc core và skill theo bước. So sánh cả gói, không tách riêng ảnh hưởng của plugin hay riêng router.
- Tám agent mới dùng chung cấu hình model, không kế thừa hội thoại hay đọc lời giải của nhau. Thứ tự gửi S1 A→B, L1 B→A, S2 B→A, L2 A→B. Có thời gian chạy chồng lấn. Ở cặp S1, cả hai lệnh Git kiểm tra ban đầu thấy tên file kho cha. Các phiên sau được nhắc tránh Git ở kho cha. So phạm vi bằng hash file trước/sau, loại cache của công cụ. Thư mục riêng là cách cô lập theo chỉ dẫn và bản sao, không phải VM riêng.

## Cách đo

[CSV 8 phiên](runs.csv) dùng [session_metrics](../../../tools/benchmark.py) trên từng phiên con đã kết thúc, ghép theo parent và tên lượt. Chỉ lưu số tổng hợp. Tổng token bằng input gồm cache cộng output đã gồm reasoning. Cột `no_cache_plus_output` bằng input trừ cached input rồi cộng output. Không quy đổi ra tiền. Thời gian một lượt tính từ task_started đến task_complete, bao gồm thời gian đọc và chạy test. Không tính tạo snapshot và chấm bên ngoài. Trung bình cộng trên các phiên, tránh cộng thành thời gian chờ khi chạy đồng thời.

Đối chiếu thông báo kế hoạch trước bản vá, lệnh đọc source, test, kết quả và tự review cuối phiên. `red_before_source` yêu cầu quan sát test lỗi trên code cũ trước khi sửa. `agent_mutation` ghi agent tự chủ động thử biến thể lỗi trong lúc review. Không cộng điểm vì viết nhiều test hoặc ít dòng hơn.

[Chi tiết kiểm chứng](checks.json) gồm mã băm, kiểm tra theo ca và kết quả test đột biến. Các phép chấm áp dụng cùng cách cho A và B.

1. [Oracle CLI](verify.py) gồm 8 ca đúng, 12 ca sai, 2 kiểm tra cấu hình/I/O và 2 ca giữ luồng cũ bằng mock. Chạy đối chứng trên source gốc,cả hai đều thiếu 8/8 kết quả preview hợp lệ và giữ hai ca luồng cũ. Với Stock, ca tương lai dùng 2029 theo thời điểm chạy năm 2026.
2. [Kiểm biên bổ sung](sweep.py) tạo 120 khoảng cố định cho từng bản. Liệt kê từng ngày làm kỳ vọng độc lập. S thử biên tròn ngày ± một giờ. L thử ± một microsecond và thay offset. Việc duyệt từng cửa sổ chỉ ở oracle, code trong bản vá cần O(1).
3. [Test đột biến](mutants.py) chạy lại test agent trên bản gốc đã sửa, bản bọc không đổi hành vi, rồi 6 lỗi riêng. Đếm thừa ở biên tròn, bỏ giờ lẻ cuối, trả mốc cuối bằng mốc đầu, mất phần microsecond, chấp nhận đồng thời report và không chạy luồng thường. Chỉ chấm phát hiện khi biến thể thực sự được gọi và assertion thất bại. Lần đầu bộ chấm chưa bắt được việc unittest nạp lại module. Đã sửa cách gắn biến thể, chạy lại và kiểm bộ đếm kích hoạt. Số assertion lỗi trong subtest có thể nhiều hơn số phương thức test.
4. [Kiểm tương thích bổ sung](caller.py) dành cho LapLapTech. Mock dotenv từ lúc import, gọi thẳng hàm hoặc đi qua CLI thường, dừng ngay trước khi lấy lookback. Tách khỏi điểm 24 ca vì thêm sau khi xem khác biệt mã. Không mở DB.

## Tái kiểm tra bản vá

Dùng snapshot sạch đúng SHA trong thư mục thử riêng. Các [patch](patches/) chỉ chứa diff CLI và test do agent tạo. Kiểm lại SHA-256 của patch và hai file sau khi chuẩn hóa xuống dòng LF theo `checks.json`. Không áp vào dự án đang dùng. Ví dụ dưới đây chạy từ snapshot thử của S với Python đã cài dependencies của dự án. Đặt `$evidence` trỏ tới thư mục chứa báo cáo.

```powershell
git apply --unidiff-zero "$evidence/patches/SA1.patch"
python -B "$evidence/verify.py" S
python -B "$evidence/sweep.py" S
foreach ($m in "base","control","exact","partial","last","format","report","normal") {
    python -B "$evidence/mutants.py" S $m
}
```

Đối với L, dùng patch L và mã L, bỏ hai biến môi trường URL DB test trước khi chạy. Kiểm bổ sung bằng `python -B "$evidence/caller.py"`. Đọc dòng MEASURE của từng lần chạy. Không dùng exit code của script mutation để kết luận một biến thể bị phát hiện. Các số token là kết quả quan sát của 8 phiên đã chạy. Chạy lại các bản vá chỉ tái kiểm được chất lượng đầu ra.

## Giới hạn

Chỉ có hai lần lặp cho mỗi nhóm tại mỗi repo và một dạng task. Đây là tính năng CLI cục bộ chạm quy tắc backfill, không đo throughput ETL hoặc chính xác số liệu trong warehouse. Môi trường host và cache không bị đặt lại. Tự review của tác giả khác review độc lập. Bằng chứng bổ sung đến từ bộ chấm chung và kiểm tra caller. Không chạy API ngoài, Docker, DAG, backfill thật hay kiểm thử DB.
