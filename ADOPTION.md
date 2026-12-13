# Dùng bộ chung cho agent

Trong DE_Foundation, quy tắc chính nằm ở [rules/core.md](rules/core.md). [AGENTS.md](AGENTS.md) bổ sung hướng dẫn riêng của kho. [Claude](CLAUDE.md), [Gemini](GEMINI.md), [Copilot](.github/copilot-instructions.md) và [Cursor](.cursor/rules/de-foundation.mdc) có tệp hướng dẫn trỏ về cùng nội dung. Không cần tải nguyên bộ vào prompt.

## Mang sang repo khác

Chạy ở gốc DE_Foundation với Python 3.10+ đã có sẵn. Chọn một thư mục dự án tồn tại và thuộc phạm vi được phép sửa. Có thể thử an toàn trong thư mục tạm như dưới đây.

```powershell
$target = Join-Path ([IO.Path]::GetTempPath()) ("DE-demo-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $target
python tools/adopt.py "$target"
python tools/adopt.py "$target" --apply
python tools/adopt.py "$target" --check
```

- Mặc định chỉ in danh sách dự kiến. `--apply` thêm bản sao chọn lọc vào `.de-foundation/` cùng chỉ dẫn ở gốc đích. `--check` trả mã 0 nếu đủ, 1 nếu còn thiếu, 2 nếu xung đột hoặc lỗi. Bản cài là snapshot riêng. Khi kiểm tra lại dùng cùng lựa chọn agent.
- Ở gốc repo Git, xem thêm cảnh báo `ignored by Git`. Mã 0 chỉ xác nhận bản cài trên máy. Repo chặn `*.csv` có thể mất bốn fixture khi clone. Nếu muốn chia sẻ bài tập, chỉ cho phép đúng các tệp mẫu trong `.de-foundation/examples/retail/`. Giữ nguyên chính sách với dữ liệu thật và hướng dẫn riêng trên máy. Công cụ không chỉnh `.gitignore` hoặc stage file. Khác biệt riêng về xuống dòng LF/CRLF được chấp nhận.
- Mặc định tạo cả năm đầu vào. Chỉ cần hai thì thêm `--agent agents --agent claude` vào từng lệnh. Các lựa chọn khác là `gemini`, `copilot`, `cursor`.
- Với Markdown đã có, công cụ nối một khối được đánh dấu ở cuối và giữ nguyên các byte cũ. Tệp Cursor khác nội dung, chỉ dẫn đã sửa hoặc tệp trong gói đã khác sẽ làm công cụ dừng để bạn xem diff. Không tự hợp nhất quy tắc xung đột. Đọc lại chỉ dẫn repo đích sau khi thêm.
- Không sửa Git, cài plugin, tạo lịch, sao chép sách, sổ tay, file môi trường hoặc đổi mẫu PR thật của repo đích. Mẫu PR tham khảo nằm trong `.de-foundation/.github/`. Các bài tập, công cụ và test ví dụ chạy từ thư mục `.de-foundation`. Lệnh kiểm tra ứng dụng luôn theo repo đích.
- Thực hiện khi không có tiến trình khác đang sửa các tệp này. Công cụ kiểm tra trước khi ghi nhưng không phải transaction. Nếu bị ngắt, chạy lại preview và kiểm diff trước khi tiếp tục.

## Khi thêm agent mới

Tìm nơi agent nhận chỉ dẫn của dự án. Dùng mẫu dưới đây nếu chưa có adapter. Với agent không đọc được file, cung cấp nội dung quy tắc và đúng một skill liên quan qua kênh được phép. Nếu đang ở chính kho nguồn, bỏ tiền tố `.de-foundation/`.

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
