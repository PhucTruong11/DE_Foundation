---
name: de-case-study
description: Xây dựng hoặc chấm case study Data Engineering theo quyết định kinh doanh, thiết kế dữ liệu, test, bằng chứng và insight có thể bác bỏ.
---

1. Bắt đầu từ [bộ câu hỏi nghiệp vụ](../../playbooks/business.md) và [case chuyên sâu](../../domains/README.md). Chọn một quyết định và một sai lầm tốn kém có thể xảy ra nếu KPI sai.
2. Điền [mẫu case](../../templates/case-study.md). Vẽ vòng đời, liệt kê nguồn sự thật từng trạng thái, thời điểm có thể biết, hợp đồng và định nghĩa loại trừ. Dùng dữ liệu công khai được phép hoặc giả lập có nhãn.
3. Tính tay một ví dụ và một phản ví dụ. Thiết kế một thử nghiệm khiến cách làm sai vẫn qua được test tổng. Nêu lý do chọn batch, incremental hoặc stream theo độ trễ, khả năng phục hồi và chi phí.
4. Chạy kiểm tra nhỏ nhất đủ phân biệt giả thuyết. Ghi rõ phần làm thật và phần thiết kế. Đối chiếu [tiêu chí chấm](../../rules/case-study.md).
5. Kết luận bằng hành động, người thực hiện, độ chắc chắn, cách theo dõi kết quả và dấu hiệu cần đảo quyết định. Không biến quan sát thành khẳng định nguyên nhân.
