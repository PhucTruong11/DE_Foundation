# Quy ước Git và GitHub

## Hai kho riêng khi làm việc trong DE_Foundation

Chạy từ `DE_Foundation`. Kiểm tra thư mục đích trước khi stage, commit hoặc đồng bộ.

```powershell
git rev-parse --show-toplevel
git status -sb
git remote -v
git -C thu_vien_cua_xom_data status -sb
git -C thu_vien_cua_xom_data remote -v
```

Kho gốc chứa hướng dẫn, mẫu, skill và công cụ riêng. Thư viện theo dõi `tunguyenn99/thu_vien_cua_xom_data`, được bỏ qua ở kho gốc. Giữ bản cá nhân trên `dev-personal-library`, bản tham khảo ở `main`. Không thêm cưỡng bức thư viện vào index của Foundation. Khi mang bộ quy tắc sang dự án khác, bỏ qua phần hai kho này.

- Máy mới, chưa có thư viện, dùng `git clone -c core.longpaths=true https://github.com/tunguyenn99/thu_vien_cua_xom_data.git thu_vien_cua_xom_data`.
- Muốn xem bản mới, dùng `git -C thu_vien_cua_xom_data fetch origin` rồi `git -C thu_vien_cua_xom_data diff --stat HEAD...origin/main`. Trước khi chuyển nhánh, bảo toàn thay đổi cá nhân. Chỉ khi đã lưu công việc và cây sạch mới tích hợp phần mong muốn từ `origin/main` vào nhánh cá nhân. Kiểm lại README, nguồn và các liên kết. Không đẩy bản cá nhân về remote tác giả.

## Một thay đổi có thể duyệt độc lập

1. **Xác định gốc.** Với kho mới chưa có commit, chủ kho kiểm tra từng tệp và tạo commit nền trên `main` trước. Khi đã có remote riêng, kiểm tra đúng chủ sở hữu và nhánh mặc định, đồng bộ nhánh gốc sạch bằng `git pull --ff-only`. Không dùng URL thư viện làm remote cho Foundation.
2. **Tạo nhánh** `git switch -c dev-order-refunds` từ nhánh gốc đã cập nhật. Dùng `dev-<topic>`, một quyết định nghiệp vụ hoặc một lỗi mỗi PR. Tách thay đổi hành vi khỏi dọn định dạng.
3. **Kiểm tra** `git diff --stat`, `git diff`. Chạy bộ test liên quan, xem dữ liệu nhạy cảm, file sinh tự động, dependency và thay đổi ngoài phạm vi. Ghi lại kiểm tra chưa chạy.
4. **Stage có chọn lọc.** Ví dụ khi sửa tài liệu review, chạy các lệnh bên dưới. Đọc toàn bộ diff staged. Nếu có file ngoài ý muốn, bỏ riêng nó khỏi staging rồi kiểm tra lại.
5. **Trên GitHub** khi đã được phép chia sẻ, đẩy nhánh lên đúng kho của bạn và mở PR vào nhánh gốc với [mẫu PR](../.github/pull_request_template.md). Đặt tiêu đề mô tả hành vi. Gắn issue, Spec, SHA, bằng chứng và người hiểu nghiệp vụ. Đưa mục chưa rõ vào Draft.
6. **Merge và phục hồi.** Duyệt trên SHA mới nhất, chạy lại bằng chứng bị ảnh hưởng sau mỗi sửa đổi. Theo chính sách repo, có thể squash một PR thành một commit. Khi cần hoàn tác trên nhánh chung, ưu tiên PR revert. Kiểm tra riêng dữ liệu, snapshot và checkpoint vì việc hoàn tác code không phục hồi dữ liệu đã ghi.

```powershell
git add -- playbooks/review.md
git diff --cached --check
git diff --cached
git commit -m "docs: add refund reconciliation review case"
```

## Quy tắc đề xuất cho kho GitHub của đội

- Bảo vệ nhánh mặc định, merge qua PR, cấm force push, yêu cầu kiểm tra liên quan và reviewer độc lập. Với thay đổi KPI hoặc dữ liệu nhạy cảm, chỉ định người có trách nhiệm duyệt nghĩa hoặc quyền truy cập.
- Dùng `feat`, `fix`, `test`, `docs`, `refactor`, `chore` theo mục đích. Tránh tiêu đề chỉ có “update” hoặc “AI generated”.
- Khi xung đột, đối chiếu lại Spec và test của cả hai phía. Tránh tự chọn toàn bộ một phía cho logic nghiệp vụ.
- Không đưa secrets, file môi trường, log thô, dữ liệu khách hàng hoặc sách tham khảo vào PR. Nếu lộ bí mật, báo chủ sở hữu để xử lý và thay khóa theo quy trình của đội.

## Kiểm tra trước và sau merge

1. Đối chiếu repo, nhánh đích và SHA mới nhất với mã đã review. Xem từng job, số test và bước bị bỏ qua. Nếu CI chưa chạy hoặc không có quyền xem, ghi NOT_RUN. Khi head thay đổi, kiểm lại trên SHA mới.
2. Khi được giao merge, kiểm yêu cầu của repo và chỉ merge đúng head đã xác minh. Sau đó kiểm trạng thái PR, fetch và pull nhánh đích bằng `--ff-only` khi working tree an toàn. Xem riêng CI sau merge nếu có.
3. Khi được giao đồng bộ nhiều nhánh, liệt kê nhánh, upstream và worktree. Chỉ fast-forward nhánh đã nằm trong lịch sử đích. Báo riêng nhánh có commit độc lập, nhánh bot và nhánh thiếu upstream. Chỉ push những ref được giao.

Trong kho DE_Foundation, CI kiểm bộ công cụ và hướng dẫn trên Linux và Windows. Với dự án đích, đọc workflow và quy định bảo vệ nhánh thực tế của dự án.
