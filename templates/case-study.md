# Case · <một quyết định cụ thể>

**Đối tượng và thời điểm** · <ai quyết định gì, khi nào, chi phí kết luận sai>. Dữ liệu <giả lập / công khai / được phép>, phiên bản, phạm vi và hạn chế.

1. **KPI** · <tử, mẫu, nhóm đủ điều kiện, loại trừ, đơn vị, cohort, cutoff>. Nếu dữ liệu chưa đủ thì hiển thị gì?
2. **Vòng đời** · <hành vi → sự kiện → trạng thái → nguồn chuẩn>. Khóa, grain, thời gian hiệu lực và thời gian biết của từng nguồn.
3. **Thiết kế** · <nguồn → lớp xử lý → consumer>. Hai lựa chọn và lý do chọn, owner, phạm vi ghi, late updates, retry, rollback, chi phí.
4. **Kỳ vọng độc lập** · <3–10 dòng mẫu, ca chuẩn, ca ngoại lệ, tính tay, cách làm sai vẫn qua kiểm tra yếu>.
5. **Chứng minh** · <phiên bản, lệnh, môi trường, bảng AC/NFR, kết quả theo nhóm, phần chưa chạy>. Tách benchmark khỏi correctness.
6. **Insight** · <quan sát có mẫu số> → <hai giả thuyết> → <kiểm tra phân biệt> → <hành động có điều kiện, người thực hiện, dấu hiệu dừng>.
7. **Tự review** · <điểm từng hàng theo [tiêu chí](../rules/case-study.md), lỗi chặn, điều chưa biết và cách xác minh>.
