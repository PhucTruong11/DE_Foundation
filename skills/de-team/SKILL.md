---
name: de-team
description: Chia việc theo Spec Kit khi nhiều agent cùng sửa một project DE. Kiểm phụ thuộc, quyền ghi, bằng chứng và bàn giao. Bỏ qua cho việc đơn lẻ.
---

## Trước khi phân công

1. Đọc yêu cầu, AGENTS.md và quy tắc gần file đích. Ghi repo, SHA gốc, thay đổi chưa commit, quyền thực thi và một người điều phối. Chỉ lập kế hoạch nếu đó là phạm vi được giao. Không tự khởi chạy agent, tạo worktree, sửa code hoặc ghi dữ liệu vì có bảng phân công.
2. Khi có Spec Kit, đọc đúng feature đang làm trong `specs/<feature>/` và các nguyên tắc tại `.specify/memory/constitution.md` nếu có. Theo thứ tự **spec.md → plan.md → tasks.md**. Tách yêu cầu thành user story kiểm được độc lập. Gắn mỗi AC với kết quả mong đợi, dữ liệu mẫu, người xác nhận và tiêu chí dừng. Nếu spec, plan và code mâu thuẫn, nêu khác biệt và chặn riêng phần liên quan.
3. Nếu cần tra mẫu gốc, từ gốc toolkit đọc đúng tệp trong `.local/upstream/spec-kit/templates/` như `tasks-template.md`. Khi thiếu, dùng [Spec](../../templates/spec.md) và [bảng mẫu](../../examples/team/tasks.md) ngay trong chat hoặc issue. Không chạy init lên project đang có hay chép cả bộ template.

## Phân công theo phạm vi ghi

- Một người cập nhật bảng và ghép thay đổi. Mỗi task có một owner, ID duy nhất, AC, tập file và tài nguyên có thể ghi. Chốt interface trước khi tách. Chỉ gắn `[P]` khi có thể hoàn tất độc lập, không đọc kết quả đang được nhánh khác sửa. Đặt việc phụ thuộc vào đợt sau. Tách các agent sửa cùng file hoặc cùng bảng, partition, checkpoint, alias, manifest, môi trường test hay thư mục output.
- Dùng [team.py](../../tools/README.md#kiểm-tra-bảng-phân-công) trên bảng đã bổ sung metadata. Đừng sửa định dạng bảng gốc nếu plugin dự án yêu cầu giữ nguyên. Có thể xuất một bản tạm để kiểm. `ready` chỉ nêu ứng viên. Điều phối viên kiểm lại phiên bản, cấp việc một lần, ghi nhận người nhận. Khi host không hỗ trợ phân công, xử lý tuần tự trên cùng AC.
- Mỗi agent nhận đúng lát cắt, đầu vào ổn định, file được sửa, lệnh test, điều cấm và điểm trả kết quả. Dùng fixture riêng và thư mục tạm riêng cho từng worker. Không checkout nhánh, reset, stash hay stage thay đổi của người khác trên cây dùng chung. Nếu cần mở rộng phạm vi, dừng và xin điều phối lại trước khi sửa.
- Ví dụ Stock, hai agent có thể sửa parser nến và viết fixture UTC độc lập theo hợp đồng. Cả hai không được cùng đẩy watermark. Với Laplaptech, tách test đối soát khỏi logic Gold. Chỉ một writer được publish khi có quyền.

## Ghép và nghiệm thu

Người làm trả [bàn giao](../../templates/handoff.md) kèm ID, AC, SHA gốc, diff, test, rủi ro. Chỉ điều phối viên đánh dấu xong sau khi đối chiếu kết quả. Khi hợp đồng đổi, mở lại các task phụ thuộc. Review độc lập trên bản ghép, so diff thực với phạm vi đã cấp, chạy kiểm tra tích hợp có liên quan và xác minh replay, lỗi giữa chừng, rollback nếu chạm dữ liệu. Không suy PASS từ checkbox. Báo phần chưa kiểm.

Tham chiếu [GitHub Spec Kit](https://github.com/github/spec-kit/blob/ef49c03881f773da55019f50bc41156a6334ec43/templates/tasks-template.md). Trường owner, ac, writes và quy tắc nhóm liên tiếp là mở rộng của toolkit.
