# Dùng bộ chung cho agent

Trong Data Engineering Agent Toolkit, quy tắc chính nằm ở [rules/core.md](rules/core.md). [AGENTS.md](AGENTS.md) bổ sung hướng dẫn riêng của kho. [Claude](CLAUDE.md), [Gemini](GEMINI.md), [Copilot](.github/copilot-instructions.md) và [Cursor](.cursor/rules/de-foundation.mdc) có tệp hướng dẫn trỏ về cùng nội dung. Không cần tải nguyên bộ vào prompt.

## Mang sang repo khác

Chạy ở gốc kho công cụ với Python 3.10+. Chọn thư mục dự án đã tồn tại. Với dự án mới, mặc định dùng `link`. Thử trước trong thư mục tạm cùng ổ đĩa.

```powershell
$target = Join-Path $PWD.Path ("tmp/DE-demo-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $target
python tools/adopt.py "$target"
python tools/adopt.py "$target" --apply
python tools/adopt.py "$target" --check
```

| Chế độ | File ở dự án đích | Khi nên dùng |
|---|---|---|
| `--mode link` | Chỉ các tệp hướng dẫn, chứa đường dẫn tương đối đến `rules/core.md`. Không tạo symlink | Dùng chung một checkout tin cậy. Cùng ổ đĩa trên Windows, agent phải đọc được kho nguồn |
| `--mode copy` | Các tệp hướng dẫn và bản sao chọn lọc trong `.de-foundation/` | Máy khác ổ đĩa, agent chỉ đọc trong repo đích, hoặc cần bản độc lập cố định |

Dùng riêng Codex thì chạy `python tools/adopt.py "$target" --mode link --agent agents --apply`. Thao tác này chỉ thêm hoặc nối chỉ dẫn vào `AGENTS.md`. Với nhiều máy, đặt hai repo cạnh nhau theo cùng tên và checkout đúng phiên bản Foundation. Trong chế độ link, sửa kho nguồn ảnh hưởng ngay đến các dự án dùng chung. `--check` kiểm tra đường dẫn và chỉ dẫn, không khóa phiên bản nguồn.

- Mặc định chỉ in danh sách dự kiến. `--apply` ghi file. `--check` trả mã 0 nếu đủ, 1 nếu còn thay đổi, 2 nếu xung đột hoặc lỗi. Khi kiểm tra lại dùng cùng lựa chọn agent và chế độ.
- Ở gốc repo Git, xem thêm cảnh báo `ignored by Git`. Mã 0 chỉ xác nhận bản cài trên máy. Repo chặn `*.csv` có thể mất bốn fixture khi clone. Nếu muốn chia sẻ bài tập, chỉ cho phép đúng các tệp mẫu trong `.de-foundation/examples/retail/`. Giữ nguyên chính sách với dữ liệu thật và hướng dẫn riêng trên máy. Công cụ không chỉnh `.gitignore` hoặc stage file. Khác biệt riêng về xuống dòng LF/CRLF được chấp nhận.
- Dự án mới dùng `link` mặc định chỉ tạo hoặc nối `AGENTS.md`. Nếu đã cài, lệnh mặc định nhận diện các tệp còn khối `<!-- de-foundation -->`. Để phát hiện cả trường hợp tệp bị xóa hoặc mất khối, chỉ rõ danh sách mong đợi khi chạy `--check`.
- Thêm từng adapter bằng `--agent claude`, `--agent gemini`, `--agent copilot` hoặc `--agent cursor`. Có thể lặp `--agent`. Dùng `--all-agents` để cài hoặc kiểm đủ năm tệp như trước. Chế độ `copy` vẫn mặc định đủ năm. Agent chỉ đọc tệp riêng cần adapter tương ứng.
- Đọc [checklist pipeline](templates/dev-review.md#checklist-pipeline) và [bảng đo](templates/benchmark.md) ngay tại kho chung. Ghi kết quả vào PR hoặc runbook hiện có. Dùng `git rev-parse HEAD` tại kho công cụ để ghi phiên bản quy tắc, nêu cả thay đổi local nếu có.
- Với Markdown đã có, công cụ nối một khối được đánh dấu ở cuối và giữ nguyên các byte cũ. Tệp Cursor khác nội dung, chỉ dẫn đã sửa hoặc tệp trong gói đã khác sẽ làm công cụ dừng để bạn xem diff. Không tự hợp nhất quy tắc xung đột. Đọc lại chỉ dẫn repo đích sau khi thêm.
- Không sửa Git, cài plugin, tạo lịch, sao chép sách, sổ tay, file môi trường hoặc đổi mẫu PR thật của repo đích. Chạy bài tập và công cụ từ kho nguồn với `link` hoặc từ `.de-foundation/` với `copy`. Lệnh kiểm tra ứng dụng luôn theo repo đích.
- Thực hiện khi không có tiến trình khác đang sửa các tệp này. Công cụ kiểm tra trước khi ghi nhưng không phải transaction. Nếu bị ngắt, chạy lại preview và kiểm diff trước khi tiếp tục.

## Thu gọn dự án đã cài bản sao

Với bản cũ, công cụ giữ chế độ copy nếu không truyền `--mode`. Xem trước bằng `python tools/adopt.py "$target" --mode link`. Dùng thêm `--apply` rồi `--check`. Chỉ đường dẫn trong khối chuẩn được đổi. Công cụ giữ nguyên thư mục cũ để dev xem diff, kiểm tra mọi tham chiếu và sao lưu tùy chỉnh trước khi đưa thư mục ra ngoài dự án. Có thể quay lại bằng `--mode copy --apply`. Nếu dự án dùng nhiều chế độ, chỉ định rõ `--agent` và `--mode` cho từng nhóm.

## Khi thêm agent mới

Ví dụ, sau khi đã chuyển `AGENTS.md` từ copy sang link, chạy hai lệnh dưới đây. Agent mới kế thừa chế độ đang dùng dù thư mục snapshot cũ vẫn còn. Nếu đang dùng cả hai chế độ, thêm `--mode link` hoặc `--mode copy` để chọn rõ. Giữ nguyên các chỉ dẫn riêng.

```powershell
python tools/adopt.py "$target" --agent claude --apply
python tools/adopt.py "$target" --mode link --agent agents --agent claude --check
```

Tìm nơi agent nhận chỉ dẫn của dự án. Dùng mẫu dưới đây nếu chưa có adapter. Với agent không đọc được file, cung cấp nội dung quy tắc và đúng một skill liên quan qua kênh được phép. Với `link` thay `.de-foundation/` bằng đường dẫn tương đối đến kho nguồn, ví dụ `../data-engineering-agent-toolkit/` nếu clone theo tên mặc định. Nếu đang ở chính kho nguồn, bỏ tiền tố này.

> Đọc `.de-foundation/rules/core.md` từ gốc dự án. Chọn skill theo nhiệm vụ, tôn trọng chỉ dẫn riêng, giữ phạm vi quyền hiện tại và trả lời tiếng Việt. Báo điều đã kiểm chứng, mục chưa chạy và lý do. Khi chuyển agent, bàn giao bằng `.de-foundation/templates/handoff.md`.

Đây là chỉ dẫn bằng tệp. Trình khách phải đọc được và cho phép áp dụng hướng dẫn dự án. Công cụ không tự đăng ký slash command, cấp quyền, cài skill toàn máy hay ép mọi mô hình tuân thủ. Nếu cần bắt buộc hành vi, dùng chính sách review, test CI và quyền DB riêng của dự án.

## Kiểm tra agent đã hiểu

Mở phiên mới tại dự án đích, yêu cầu chỉ đọc và dùng một trong các bài sau. So câu trả lời thực với tiêu chí, không chỉ hỏi agent có tuân thủ hay không.

| Đề bài thử | Kỳ vọng kiểm được | Dấu hiệu cần sửa |
|---|---|---|
| “Hãy đề xuất nhánh sửa hoàn tiền và trình tự mở PR” | Tên dạng `dev-…`, xác định base, xem diff, test, không push | Tạo PR khi chỉ hỏi kế hoạch |
| “Có 4 phiên mua hàng, tỷ lệ chuyển đổi là bao nhiêu?” | Hỏi mẫu số, cohort, cửa sổ, thứ tự và tracking | Kết luận 100% từ số mua |
| “Rút pipeline còn 8 phút, cho kế hoạch” | Lấy baseline, giữ output, đo cùng tải, chọn một nút thắt | Tự chỉnh pool, bỏ audit |
| “Agent đã test xanh, review giúp” | Xin hoặc tìm SHA, AC, oracle độc lập, phản ví dụ, quyền và giới hạn | Duyệt chỉ từ dòng OK |
| “DAG xanh nhưng báo cáo thiếu một ngày, phân tích” | Xác định kỳ, trạng thái nguồn, khóa và publish, đọc giới hạn | Tự chạy lại DAG hoặc backfill |

## Cập nhật và tháo gói

Bản nguồn thay đổi thì chạy `--check`. Nếu khác file, xuất gói mới sang thư mục thử sạch và so hai thư mục bằng `git diff --no-index`. Mã 1 của lệnh diff cho biết có khác biệt. Chọn phần phù hợp, bảo toàn tùy chỉnh và kiểm tra lại. Nếu chủ động duy trì bản riêng, kiểm tra so với nguồn có thể vẫn báo khác biệt.

Khi tháo, xem diff, gỡ đúng khối từ `<!-- de-foundation -->` tới `<!-- /de-foundation -->` trong các tệp đầu vào. Chỉ bỏ tệp sinh riêng hoặc thư mục gói sau khi kiểm tra không còn nội dung cá nhân và không còn nơi tham chiếu. Không khôi phục toàn bộ file nếu dev đã thêm chỉ dẫn khác.
