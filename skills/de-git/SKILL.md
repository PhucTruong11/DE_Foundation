---
name: de-git
description: Dùng khi chuẩn bị nhánh, tách commit, xử lý conflict, kiểm diff, bàn giao PR GitHub hoặc hoàn tác thay đổi DE.
---

Đọc [quy ước Git](../../playbooks/git-github.md) phần phù hợp. Lệnh trong tài liệu là ví dụ, không mặc nhiên cho phép push.

1. Xác định Git root và repo đích. Đọc `git status -sb`, `git diff --stat`, `git diff --cached --stat` và file chưa theo dõi. Tách thay đổi người dùng khỏi phần được giao. Nếu HEAD chưa tồn tại, không giả định có base để diff.
2. Dùng `dev-<topic>` cho nhánh công việc mới. Chọn base theo nhánh đích thật. Khi review PR đã có base và head, so diff ba chấm từ base tới head, kiểm SHA, xem riêng thay đổi cục bộ. Không tự chuyển nhánh khi có nguy cơ đè công việc.
3. Tách commit theo hành vi có thể kiểm chứng. Gắn test với thay đổi logic. Tách refactor, migration và thay đổi dữ liệu khi có ranh giới triển khai an toàn. Đọc staged diff, kiểm tra whitespace, secrets, artifact, sample thật và lock. Stage theo path hoặc hunk khi được giao commit.
4. Xung đột SQL cần so grain, logic incremental và kỳ vọng hai phía, chạy lại test chịu ảnh hưởng. Trên lịch sử dùng chung, đề xuất revert có kế hoạch phục hồi dữ liệu riêng. Không force push hoặc xóa thay đổi để có cây sạch.
5. Trả nhánh/base, nhóm file, lệnh kiểm tra và rủi ro. Nếu cần PR, điền [mẫu](../../.github/pull_request_template.md) dưới dạng bản nháp. Chỉ tạo từ xa khi được giao.
6. Khi được giao merge hoặc đồng bộ, làm theo [kiểm tra trước và sau merge](../../playbooks/git-github.md#kiểm-tra-trước-và-sau-merge). Báo SHA đã kiểm, SHA đã merge và nhánh còn lệch.
