# Công cụ DE Foundation

Tại kho nguồn, `tools/adopt.py` mặc định nối hoặc tạo `AGENTS.md` cho dự án mới để đọc hướng dẫn chung. Xem `ADOPTION.md` ở gốc DE_Foundation để chọn thêm agent hoặc xuất bản sao bằng `--mode copy`. Bản copy có đối soát và benchmark. Doctor và kho bài học dùng tại Foundation. Chạy lệnh dưới đây từ gốc bộ công cụ.

## Chọn context

Chọn **bước làm trước**, giữ kiểm tra theo chủ đề kỹ thuật. Router hoạt động cục bộ với Python chuẩn. Các quy tắc [Superpowers và Ponytail](../rules/code.md#từ-plan-qua-code-đến-review) dùng chung cho mọi agent.

| Lệnh thử | Hành vi mong đợi |
|---|---|
| `python tools/route.py "Lập kế hoạch join đơn hàng e-commerce" --json` | Plan, chỉ đọc, có ca join và mục ecommerce |
| `python tools/route.py "Triển khai theo plan đã duyệt cho dbt" --json` | Code, dùng skill pipeline |
| `python tools/route.py "Review replay payload, chỉ đọc" --json` | Review, Critical, giữ kiểm tra replay |
| `python tools/route.py "Lập plan rồi code rồi review dbt" --json` | Theo thứ tự plan → code → review, dùng chung AC và bằng chứng |
| `python tools/route.py "Thêm cờ --preview-backfill chia cửa sổ 24h, không ghi dữ liệu" --json` | Standard (`preview_dry_run`), kiểm caller trực tiếp và không nạp skill thừa |

- `workflow` liệt kê các bước được nhận diện. Có thể rỗng với tác vụ riêng như Git hoặc discovery. `topic` giữ chủ đề. `skill` là điểm bắt đầu, ưu tiên plan hoặc review khi đó là bước đầu. Khi `workflow` có nhiều bước ở mức `critical`, trường `stage_skills` chỉ rõ skill cần nạp theo từng bước để tránh nạp thừa ngay lượt đầu; ở `standard` (`load_skill=false`) bám prompt ngắn, không cần đọc trọn bộ skill. `--topic plan` và `--topic review` giới hạn trong bước đó. Chuyển skill theo [bảng điều hướng](../rules/core.md#chọn-đường-đi) khi sang bước khác.
- `read_only=true` giữ nguyên code, dịch vụ và dữ liệu. Giá trị false không cấp quyền ghi. Router dùng từ khóa, có thể hiểu sai yêu cầu nhiều mệnh đề hoặc điều kiện phê duyệt. Ưu tiên yêu cầu thật, tách câu phức tạp thành từng bước và chờ ở đúng mốc người dùng yêu cầu.
- `domains` chỉ gợi ý [mục nghiệp vụ](../domains/README.md). Fast bỏ qua mục này. Doctor dùng cùng từ khóa và trả đường dẫn trong `signals.domain_guides`. Tín hiệu `events` của Doctor vẫn trỏ về mục product. Chỉ đọc mục cần dùng.

```powershell
python tools/route.py "review replay nến 1h" --json
python tools/route.py "backfill event, id trống gây lỗi" --kind json
python tools/route.py "tối ưu dbt" --topic performance
python tools/route.py "Sửa thông báo lỗi" --json
python tools/route.py "Sửa typo README pipeline. Trong tiêu đề đầu sửa Quantamentals thành Quantamental Chỉ sửa README.md." --json
python tools/route.py "Đổi nhãn 'ok' thành 'success' trong record ở src/ingestion/state_store.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi." --observed state --observed watermark --json
python tools/route.py "Đối soát hai nguồn" --mode standard --json
python tools/route.py "đổi nhãn watermark" --mode fast --json
```

[Router](route.py) nhận mô tả đã lược thông tin riêng, tách đường dẫn file, chuỗi trích dẫn an toàn và mệnh đề phủ định khỏi hành động thật để phân loại theo **ma trận độ phức tạp × rủi ro**. Mặc định in chỉ dẫn ngắn, `--json` trả thêm `topic`, `skill`, `mode`, `load_skill`, `risk`, `complexity` và mã lý do ngắn `reason` (không in lại dữ liệu riêng). Dùng `--topic` nếu cần chốt chủ đề và `--kind` để chọn ca giá trị khi replay. Router không đọc repo hay tự gắn vào phiên agent.

Mặc định `--mode auto` chọn `fast` cho sửa tài liệu thuần văn bản/link hoặc sửa cục bộ rủi ro thấp, `standard` khi chưa đủ thông tin, tài liệu dài, thay đổi hành vi thường hoặc chế độ `preview`/`dry-run` thuần (không chạm ghi thật/state/quyền), `critical` khi có tín hiệu tác động cao thực sự (watermark, backfill/replay ghi thật, SCD2, migration, đổi grain, dữ liệu đã công bố, sửa lệnh vận hành như `--dry-run` sang `--apply`). Dùng `--observed <tín-hiệu>` hoặc hàm `route.reassess` sau khi đọc source. Khi có nhiều tín hiệu, ưu tiên mức cao nhất. Chỉ hạ Standard tạm chọn khi hết rủi ro, không có yêu cầu chỉ đọc và không bị khóa mức tối thiểu.

| Ví dụ về phạm vi trong v1.0 Stable | Kết quả mong đợi |
|---|---|
| Chạy backfill `--dry-run` | Standard, chỉ tính kế hoạch |
| Thêm `--dry-run` và thực hiện replay | Critical, kiểm cả bước replay độc lập |
| Lập plan rồi code. Chỉ review diff trong phạm vi bài này | `plan → code → review`, giới hạn ở bước review |
| Chỉ review diff, sửa sau khi tui xác nhận | `review`, giữ chế độ chỉ đọc |

Mức kiểm chứng không cấp quyền chạy job. Yêu cầu chỉ đọc hoặc chờ duyệt luôn có hiệu lực.

| Chuyển mức | Tín hiệu quan sát |
|---|---|
| fast -> critical | `state`, `watermark`, `sql_contract`, `publish`, `permission`, `history`, `schema_breaking`, `schedule`, `pii`, `recovery`, `data_loss` |
| fast -> standard | `behavior`, `consumer`, `contract`, `multi_file`, `test_mismatch`, `ops_command` |
| standard -> fast | `display_only`, `doc_prose_only`, `local_only` |

Chỉ ghép nguyên văn `skill` khi `load_skill` là true hoặc khi dự án yêu cầu.

Với chính tả hoặc link nội bộ rõ đích trong tài liệu, sửa đúng chỗ, kiểm tồn tại file và đường dẫn tương đối (không mở cả file đích); có `#anchor` chỉ kiểm heading đích; trùng tên mới đọc tiêu đề phân biệt; rà diff rồi dừng. Nếu yêu cầu gồm nhiều việc, áp mức cao nhất cho phần phụ thuộc chung. Khi phát hiện thay đổi hành vi hoặc state sau khi đọc code, ghi một dòng chuyển mức và giữ nguyên nhánh rủi ro trước khi làm tiếp.

## Kiểm tra bảng phân công

Với đề chuyên biệt, router có thể trả `load_skill=true` cho một skill ở Standard. Khi có `support_skills`, đọc đúng phần cần thiết theo `prompt`, giữ nguyên workflow và quyền của đề chính. Ví dụ chỉ lập kế hoạch chia việc vẫn giữ quyền chỉ đọc. Fast bỏ qua skill phối hợp.

Chạy `python tools/team.py examples/team/tasks.md` từ gốc toolkit. Dùng [mẫu](../examples/team/tasks.md) để bổ sung thông tin cho danh sách Spec Kit. Mỗi dòng task có dạng sau.

```text
- [ ] T002 [P] [US1] Sửa writer | owner=dev | ac=AC1,AC2 | writes=src/load.py,@db/state
```

- Checkbox trống là việc mở, x hoặc X là đã hoàn tất. Dùng ID T kèm ít nhất ba chữ số. Giữ mỗi task trên một dòng, không dùng dấu gạch đứng trong mô tả. Thứ tự file quyết định phụ thuộc. Các task `[P]` liên tiếp tạo một đợt song song, kể cả khi có heading ở giữa. Task thiếu `[P]` tạo một đợt riêng. Chèn bước ghép thật khi có phụ thuộc giữa hai nhóm.
- `writes` liệt kê đường dẫn tương đối và tài nguyên logic có tiền tố @, phân cách bằng dấu phẩy, không chứa khoảng trắng hoặc glob. Dùng `-` cho task không ghi. Thống nhất tên logic trước, ví dụ `@db/state` bao trùm `@db/state/utc`. Dùng tên thật, không dùng alias hoặc symlink.
- Mã 0 trả JSON gồm các đợt và danh sách `ready` của đợt mở đầu tiên. Mã 2 báo lỗi định dạng, trùng ID, trùng owner hoặc phạm vi ghi trong nhóm song song, hoàn thành vượt thứ tự. Chỉ kiểm khai báo. Công cụ không khóa, tự chia agent, kiểm nội dung bằng chứng, phát hiện phụ thuộc đọc ngầm hay phân tích Markdown tổng quát. Bảng Spec Kit nguyên bản thiếu metadata cần được bổ sung trước.

## Đo token một phiên

Với một file JSONL Codex đã xác định đúng agent benchmark và được phép đọc, chạy tại máy.

```powershell
python tools/benchmark.py usage "duong-dan-phien.jsonl"
python tools/benchmark.py usage "duong-dan-phien.jsonl" --metrics
```

Lệnh chỉ nhận một phiên có một task hoàn tất. Lấy `total_token_usage` cuối trước `task_complete`, không cộng các bộ đếm tích lũy. Input đã gồm cache, output đã gồm reasoning. Thêm `--metrics` (hoặc gọi `benchmark.session_metrics`) để báo thêm `uncached_input_tokens` (`input - cache`), số lượt gọi công cụ `tool_calls` và `elapsed_seconds` từ `task_started` tới `task_complete`. Thiếu dữ liệu, file nhiều task hoặc bộ đếm sai thì lệnh trả lỗi, không thay bằng số ký tự. Chỉ lưu số tổng hợp vào bảng benchmark. Không commit log phiên, prompt riêng, nội dung lệnh hay thông tin xác thực.

## Kiểm phục hồi cho Critical

Dùng khi hợp đồng yêu cầu lỗi trước công bố giữ nguyên bản cũ, retry cho kết quả đã chốt và replay không ghi. Trong fixture riêng, ghi lại dữ liệu và trạng thái trước thao tác, sau lỗi đã xác nhận, sau retry rồi sau replay. Đọc từ đích mỗi lần. Đếm ghi vật lý ở ranh giới công bố. So sánh trên cùng cửa sổ và cùng tập khóa. Ví dụ sau chỉ minh họa API với nhãn giả lập.

```python
from tools.contract import recovery

evidence = {
    "before": {"data": "v1", "state": "w1"},
    "failed": {"data": "v1", "state": "w1"},
    "expected": {"data": "v2", "state": "w2"},
    "retried": {"data": "v2", "state": "w2"},
    "replayed": {"data": "v2", "state": "w2"},
    "fault_seen": True,
    "replay_writes": 0,
}
assert recovery(evidence)["status"] == "PASS"
assert recovery(dict(evidence, replay_writes=1))["status"] == "FAIL"
```

Trong phép thử thật, dùng chuỗi chuẩn hóa hoặc digest gồm khóa, giá trị, phiên bản và state theo khóa. Tính expected độc lập. Thiếu bằng chứng hoặc chưa kích hoạt lỗi cho NOT_RUN. Trường failed trong kết quả liệt kê bước sai, không in payload. Hàm không tự tạo lỗi, ghi, rollback hay xác minh nguồn bằng chứng. Nếu thiết kế cho phép công bố từng phần hoặc replay có ghi hợp lệ, dùng tiêu chí riêng của dự án.

## Kiểm thử đột biến

```powershell
python tools/replay.py candle
python tools/replay.py event
python -m unittest discover -s tests -p test_replay.py -v
```

[Replay](replay.py) chạy trong bộ nhớ. Hai lệnh đầu tự kiểm **test mẫu** trên implementation chuẩn và chín bản mỗi bản chỉ sai một hành vi. Để chấm test do agent viết, truyền đúng suite của agent như ví dụ dưới đây. Không ghép thêm test mẫu vào điểm của agent.

| Mã | Điều cần bảo vệ |
|---|---|
| `key`, `window` | Khóa và biên thời gian của hợp đồng |
| `value` | Hai giá khác nhau dù float giống nhau, hoặc cùng JSON khác thứ tự key |
| `stale`, `metadata` | Bản cũ không thay bản mới. Kiểm cả thay đổi chỉ ở version |
| `conflict` | Cách ly cả khóa xung đột, giữ khóa tốt |
| `regress`, `count`, `mutate` | Watermark không lùi, đếm đúng số ghi, input giữ nguyên |

Hai mẫu nhận `current` là dict khóa → dòng và `rows` là list dict. Kết quả gồm dict mới, watermark, số khóa ghi và set khóa cách ly. Bản cùng version nhưng khác giá trị với đích bị cách ly. Bản mới hơn chỉ đổi metadata vẫn được ghi. Đây là lựa chọn cho hai ví dụ, cần xác minh với từng kho đích.

- `candle` nhận thêm watermark và cutoff giây UTC. Dòng có symbol, bar_ts (mở nến 1h), close dạng chuỗi decimal hợp lệ và received. Khóa (symbol, bar_ts), mốc bar_ts. Nến phải đóng và căn giờ. Hai giá khác nhau cùng khóa trong batch là xung đột.
- `event` nhận thêm watermark, start và end theo giây. Dòng có id chuỗi không trắng, received và payload dict. Trong [start, end) chỉ xét bản mới nhất mỗi id. Version và mốc dùng received. ID sai làm hỏng cả batch.

Ví dụ dùng suite đã review, không chạy tự động tệp do agent sinh. Chỉ dùng unit test đã cô lập, không nối mạng, DB hay ghi dữ liệu. Khi dùng trong gói copy, chạy từ thư mục `.de-foundation`.

```python
import unittest
from tools import replay

def suite_for(apply_batch):
    class Review(unittest.TestCase):
        def test_late(self):
            row = {"id": "k", "received": 5, "payload": {"x": 2}}
            old = {"id": "k", "received": 3, "payload": {"x": 9}}
            result = apply_batch({"k": row.copy()}, [old], 5, 0, 10)
            self.assertEqual(result, ({"k": row}, 5, 0, set()))
    return unittest.defaultTestLoader.loadTestsFromTestCase(Review)

result = replay.check("event", suite_for, ["[stale] Ghi đè phiên bản mới"])
print(result["findings"])
```

Test trên bắt lỗi `stale`, cả bộ vẫn FAIL vì thiếu các ca khác. Truyền thêm `candidate=ham_da_sua` để kiểm bộ test trên bản sửa. Với API khác, dùng `mutation.audit(suite_for, reference, mutants, findings, candidate=...)` từ [mutation.py](mutation.py). Dev cung cấp bản chuẩn độc lập và dict mã → hàm sai đã kiểm chứng. Tạo suite mới mỗi lượt, cùng ID test, không dùng lại state. Ánh xạ bằng mã trong từng chuỗi phát hiện như `[stale]`. Báo cáo giữ số thứ tự phát hiện và tên test, không sao chép payload. Dev xác minh assertion đỏ đúng nguyên nhân và biến thể thực sự khác hành vi chuẩn.

`KILLED` cần assertion thất bại, `SURVIVED` là test chưa bắt lỗi, `UNMAPPED` là thiếu mã hoặc sai mã. Suite rỗng, skip, lỗi chạy, đổi danh sách test hoặc sai trên bản chuẩn không được tính điểm đạt. Mã thoát self-test 0 khi PASS, 1 khi FAIL và 2 khi NOT_RUN. Trong CI của dự án, kiểm `result["status"]` riêng. Kết quả này không xác nhận hành vi ghi vật lý, transaction hay điều kiện công bố.

## Kiểm tra dự án và tra kinh nghiệm

```powershell
python tools/doctor.py "$target" --agent agents
python tools/doctor.py "$target" --all-agents --strict
python tools/memory.py replay
python tools/memory.py watermark --project Stock_Prediction
python tools/memory.py "dbt no-op"
python tools/memory.py --risk stale_downstream_evidence
python tools/route.py "Kiểm tra artifact dbt build trước publish" --json
```

`$target` là đường dẫn repo đích. Doctor chỉ đọc dấu hiệu trong một số file dự án, cấu hình agent và Git. Stack, thư mục model, test gợi ý và ID bài học cần được đối chiếu với runbook. Không xác nhận dịch vụ đang chạy, test đã qua hoặc agent đã hiểu. Xem cả SHA Foundation và `foundation_dirty`. Máy khác cần checkout dùng chung ở đúng vị trí với chế độ link.

- Mặc định kiểm AGENTS và các khối còn nhận diện. Lặp `--agent` để phát hiện cả file bị xóa. Mã 1 khi thiếu hoặc lệch chỉ dẫn. `--strict` còn yêu cầu có bằng chứng HEAD cho các tệp đã chọn và gói copy nếu dùng, không có thay đổi trên các tệp đó hay trộn chế độ trong nhóm. Mã 2 khi không kiểm tra được đầu vào. Nếu cấu hình chỉ dành cho máy này, giữ nguyên chính sách Git.
- Memory tìm tất cả từ khóa, không phân biệt hoa thường. Mã 1 khi không có kết quả, 2 khi index lỗi. Mở bằng chứng theo project và revision của bài học. Chỉ thêm thủ công sau review tại `library/lessons.json`. Dữ liệu lịch sử không xác nhận trạng thái hôm nay.

## Kiểm artifact dbt build

[dbt_evidence.py](dbt_evidence.py) chỉ đọc hai tệp cục bộ `manifest.json` và `run_results.json` trong cùng thư mục. Dùng cho một lần `dbt build` toàn graph chỉ có model (`table`, `view`, `incremental`) và data test. Đã kiểm với dbt 1.12.3, manifest v12 và run-results v6. Có thể chạy test mẫu mà không cần cài dbt.

```powershell
python -m unittest discover -s tests -p test_dbt_evidence.py -v
```

Với artifact của dự án, thay đường dẫn, ID exposure và ID lệnh bằng giá trị đã xác minh. Chạy từ thư mục có `tools/`.

```powershell
python tools/dbt_evidence.py "$target"
python tools/dbt_evidence.py "$target" --allow-noop exposure.shop.report --invocation-id "$invocation"
```

- Mặc định mọi dòng ngoài model và test đều bị chặn. Chỉ dùng `--allow-noop` cho từng exposure được duyệt có trong manifest. Dòng tương ứng có thể vắng mặt hoặc có trạng thái chính xác `no-op`. ID trùng vẫn là lỗi.
- So phiên bản dbt và `invocation_id` của cặp tệp. Nếu có bằng chứng bên ngoài, truyền ID lệnh dbt dự kiến từ log điều phối. ID này khác DAG run ID. Khi `invocation_pinned=false`, hai tệp cũ của cùng một lượt vẫn có thể khớp nhau.
- Mã 0 `PASS` khi tập ID và trạng thái khớp. Mã 1 `FAIL` khi sai định danh hoặc kiểm tra kết quả thất bại. Mã 2 `NOT_RUN` khi không đọc được tệp, sai định dạng hoặc loại node chưa hỗ trợ. Chỉ in số lượng và trạng thái. `models` và `tests` là số dự kiến. `missing`, `unexpected`, `duplicate` và `wrong_status` giúp khoanh vùng sai khác.
- Chọn đúng thư mục của attempt cần review. Không ghép manifest phát hành với kết quả của lệnh khác. Với selector, từng task Cosmos, seed, snapshot, ephemeral, unit test hay quy tắc chấp nhận cảnh báo khác, dùng tập kỳ vọng riêng. Công cụ không xác minh nguồn gốc release, graph đã nạp, dữ liệu DB hay quyền publish. Kiểm các phần đó theo [R11–R14](../templates/dev-review.md#checklist-pipeline).

## Kiểm nhiều cột và replay

```powershell
python tools/contract.py examples/retail/contract.json examples/retail/expected.csv examples/retail/correct.csv
python tools/contract.py examples/retail/contract.json examples/retail/expected.csv examples/retail/wrong.csv
```

[Hợp đồng bán lẻ](../examples/retail/contract.json), [nến](../examples/contracts/candles.json) và [event](../examples/contracts/events.json) là mẫu cho CSV nhỏ. Lấy `expected` từ nguồn độc lập ở cùng grain và cửa sổ. Liệt kê đủ kỳ và khóa dự kiến để phát hiện cả phân vùng bị thiếu. Kiểm đúng tập cột, không yêu cầu thứ tự dòng hoặc cột. Tất cả cột đều được so. Một đơn vị cố định có thể khai báo bằng `"constants": {"currency": "VND"}` khi có cột currency. Với nhiều đơn vị, bổ sung vào khóa nếu đơn vị thuộc grain.

- `text` so nguyên văn. `integer` so giá trị số nguyên. `decimal(p,s)` dùng số thập phân chính xác, chặn dư scale, không nhận dạng số mũ. `utc` nhận ISO 8601 có T và Z hoặc +00:00, tối đa 6 số lẻ giây. Ô rỗng chỉ được phép trong `nullable`, cấm NULL ở khóa. Khoảng trắng không thay thế NULL.
- Thêm `"replay": true` vào hợp đồng để yêu cầu `--state state.json`. Ví dụ một lượt phát lại không thay đổi với tập watermark cố định, dùng mã khóa đã ẩn danh và thời gian UTC.

```json
{
  "before": {"k1": "2026-12-10T10:00:00Z"},
  "after": {"k1": "2026-12-10T10:00:00Z"},
  "expected": {"k1": "2026-12-10T10:00:00Z"},
  "actual_writes": 0, "reported_writes": 0, "unchanged_writes": 0
}
```

Lấy số ghi thực từ đích, số báo cáo từ task, số ghi lại dòng không đổi từ audit. Kiểm hai số đầu khớp, số thứ ba bằng 0, mốc từng khóa không lùi và khớp kỳ vọng độc lập. Cần cùng cửa sổ, run và tập khóa state. Công cụ chỉ xác thực bằng chứng được cung cấp. Không dùng cho reset checkpoint có chủ đích. Mã 0 khi đạt phần bắt buộc, 1 khi dữ liệu hoặc replay lệch, 2 khi đầu vào lỗi hoặc thiếu state bắt buộc. `replay=NOT_RUN` vẫn có thể đi cùng `status=PASS` nếu chỉ yêu cầu so CSV.

## Đo chi phí và tổng hợp benchmark

```powershell
python tools/benchmark.py csv examples/retail/contract.json examples/retail/expected.csv examples/retail/correct.csv --value net_vnd --runs 30
```

`csv` đo đọc và so hai CSV trong cùng tiến trình, mỗi bên làm nóng một lượt rồi đổi thứ tự AB/BA. Gốc kiểm khóa và một cột số nguyên bằng `reconcile.read_rows`, mới kiểm toàn hợp đồng. Không tính khởi động, xuất CSV hay ETL. Byte đọc là tổng kích thước hai file, heap Python đo riêng một lượt. Thêm `--json` trước `csv` để lấy từng lượt và hash đầu vào. Chỉ đo cặp chuẩn qua cả hai kiểm tra. Đo khả năng bắt lỗi bằng ca sai riêng.

Để tổng hợp kết quả runner chạy `python tools/benchmark.py report samples.json`. Ví dụ giả lập tối thiểu cho cùng một kịch bản.

```json
{
  "before": [{"case":"replay","snapshot":"A","cache":"warm","environment":"fixture","elapsed_ms":5,"data":"PASS","state":"PASS","writes":10}],
  "after": [{"case":"replay","snapshot":"A","cache":"warm","environment":"fixture","elapsed_ms":6,"data":"PASS","state":"PASS","writes":0}]
}
```

Tách first load, incremental, replay, backfill và recovery thành các cặp riêng. Ghi phiên bản, tải, giới hạn tài nguyên và nguồn số đo vào [bảng benchmark](../templates/benchmark.md). Hai bên phải cùng điều kiện, số lượt và các trường. Có thể thêm `wal_bytes`, `read_bytes`, `heap_bytes`, `retries` và `tokens` khi có số đo thật. Với hàm chỉ đọc có thể gọi `measure(before, after, runs, context)` từ Python, mỗi hàm trả dict gồm `data`, `state` và metric. Dùng `context` gồm case, snapshot, environment và cache warm. Tránh gọi hàm có side effect vì công cụ lặp cả lượt làm nóng và đo heap.

Báo trung vị, p95 nearest rank từ 20 lượt, mức giảm so với gốc, để trống tỷ lệ khi gốc bằng 0. Giữ cả lượt lỗi. PASS chỉ phản ánh các kiểm tra đã khai báo, chưa kết luận nhanh hơn. Khi bất kỳ lượt nào FAIL (mã 1) hoặc thiếu bằng chứng NOT_RUN (mã 2 khi không có FAIL), loại kết luận tối ưu. Chỉ dùng `state=N/A` nếu ngoài phạm vi cả hai bên.

## Đối soát CSV theo khóa

Dùng [reconcile.py](reconcile.py) cho hai trích xuất nhỏ cùng cửa sổ, cùng grain và đơn vị. Công cụ chỉ đọc, dùng Python 3.10+ và nạp cả hai tệp vào bộ nhớ. Tính bộ chuẩn độc lập từ Spec, sổ kiểm soát hoặc fixture tính tay.

```powershell
python tools/reconcile.py examples/retail/expected.csv examples/retail/wrong.csv --key day channel --value net_vnd
```

- `--key` nhận một hoặc nhiều tên cột. Mỗi tổ hợp phải duy nhất, không rỗng. Khóa được so nguyên văn, giữ số 0 đầu và khoảng trắng.
- `--value` nhận một cột số nguyên có thể âm, ví dụ VND, cents hoặc số lượng. Dùng đơn vị nhỏ nhất đã chốt. Không trộn tiền tệ. Tách từng loại tiền trước khi lấy tổng.
- Đầu vào CSV UTF-8, phân cách bằng dấu phẩy, có header. Cột ngoài danh sách không tham gia so sánh giá trị. Công cụ không tự lọc ngày hoặc kiểm tra đúng múi giờ.
- Mã `0` là PASS theo khóa và giá trị đã chọn. Mã `1` là FAIL khi thiếu khóa (missing), thừa khóa (extra) hoặc khác giá trị trên khóa chung (changed). Mã `2` là lỗi đầu vào, chưa đủ bằng chứng. Xem `$LASTEXITCODE` ngay sau lệnh trong PowerShell.
- Không in giá trị khóa ra console. Tổng cũng có thể nhạy cảm, chỉ chia sẻ khi được phép. Nếu cần định vị sai lệch, so hai tệp theo khóa trong môi trường được phép.
- Hai tệp cùng nội dung không chứng minh nguồn độc lập. Tệp rỗng cần xác nhận nguồn hoàn tất theo chính sách riêng. Công cụ không chứng minh hiệu năng, replay, transaction hay tính đúng của quá trình sinh CSV.

## Đối chứng trước khi chấm

Router nhận diện schema drift, join và SCD2 từ mô tả, trả gợi ý theo rủi ro. Các hàm sau dùng cho fixture nhỏ do dev kiểm soát.

```python
from tools.contract import active_keys, check_grain
from tools.mutation import check_pair

check_pair({"closed": True, "ok": True}, {"closed": True, "ok": False},
           "ok", lambda row: row["closed"] and type(row["ok"]) is bool)
check_grain([("s", 1), ("s", 2)], [("s", 2), ("s", 1)])
assert active_keys([("X", 1, 3, 1), ("X", 5, None, 4)], known=4, at=3) == set()
```

- `check_pair` kiểm hai dict phẳng cùng cấu trúc và đúng một trường thay đổi. Predicate kiểm miền đề cho, phải nhận cả ca lỗi cần xử lý. Dev vẫn cần kiểm hai output. Với ca thiếu cột, kiểm cấu trúc bằng assertion riêng.
- `check_grain` so số lần xuất hiện từng khóa hashable với danh sách tính độc lập, cho phép lặp đúng kỳ vọng, báo lỗi nếu cả hai rỗng. Dùng riêng assertion cho số đo và ca rỗng hợp lệ.
- `active_keys` nhận các tuple (khóa, bắt đầu, kết thúc hoặc None, lúc biết) đã chọn phiên bản tại known. Hàm từ chối bản tương lai, khoảng rỗng và chồng lấn, cho phép khoảng trống. So tập khóa tại at theo [start, end) với kết quả thực. Kiểm giá trị thuộc tính, tính đầy đủ và cách chọn phiên bản riêng.
- Truyền `controls=bo_doi_chung` cho `mutation.audit`. Hàm này nhận implementation và trả bộ unittest mới từ đáp án tính tay độc lập với test agent. Bản chuẩn phải xanh, mỗi biến thể phải làm ít nhất một assertion đỏ. Nếu không, trả NOT_RUN trước khi tính điểm. Bỏ tham số này giữ hành vi cũ và không chứng minh chất lượng chuẩn. Chạy trong môi trường test cô lập, chỉ với code đã kiểm tra.

## Chi phí dev review

`python tools/benchmark.py review-summary reviews.csv` đọc CSV UTF-8 đã ẩn danh. Ví dụ minh họa cho toàn bộ PR trong một nhóm có cùng cửa sổ theo dõi 14 ngày.

```csv
scope,confirmed,minutes,rounds,first_pass,escaped
batch01-14d,yes,10,0,yes,0
batch01-14d,yes,15,2,no,3
```

Mỗi PR đã merge có một dòng do dev xác nhận. Ghi số lỗi ở escaped, giữ mô tả riêng trong review. Kết quả gồm mẫu số, trung vị phút, trung bình vòng sửa, tỷ lệ chấp nhận ngay (0 vòng sửa) và tỷ lệ PR có ít nhất một lỗi lọt. Hai tỷ lệ tính trên tổng PR, từ 0 đến 1. Thiếu phạm vi, thiếu dữ liệu hoặc chưa xác nhận thì cả lô NOT_RUN, mã thoát 2. Không điền số đo agent thay dev. Không trộn các nhóm khác nhau.

## Trạng thái bài học

`python tools/memory.py replay --project laplaptech_pipeline` mặc định chỉ tìm verified. Có thể lọc `--risk replay_noop_write`, xem riêng `--status proposed` hoặc `--status deprecated`, hoặc dùng `--all` cho cả ba trạng thái. Doctor chỉ gợi ý bài verified cùng dự án, khớp domain hoặc có nhãn công nghệ được chọn rõ như `stack:dbt` và `stack:airflow`. Nhắc đến công nghệ trong README chỉ là tín hiệu để tra cứu. Đọc `lesson_conditions` rồi đối chiếu `applies` và `exclude` với code hiện tại. Doctor và sổ tay ở kho nguồn, không kèm trong gói copy.
