# Review code do AI sinh từ góc nhìn người chịu trách nhiệm dữ liệu

**Câu hỏi quyết định** · Nếu code và test cùng hiểu sai yêu cầu, bằng chứng nào sẽ phát hiện được?

## Khi agent vừa trả code, dev làm gì trước?

Với thay đổi pipeline, chọn ca theo [checklist R1–R9](../templates/dev-review.md#checklist-pipeline) và theo một khóa tới nơi người dùng đọc. Với tối ưu, kiểm cả lô có dữ liệu mới trong [bảng đo](../templates/benchmark.md). Khi cần kết luận nhanh, ưu tiên rủi ro có thể đổi quyết định của người dùng.

1. **Yêu cầu bàn giao ngắn.** “Giữ nguyên code. Liệt kê file đã sửa, đường đi của một bản ghi, giả định tự chọn, lệnh đã chạy với mã thoát, test bị bỏ qua và rủi ro lớn nhất. Chỉ ra test nào sẽ thất bại nếu đảo điều kiện quan trọng nhất.” Dùng [mẫu bàn giao](../templates/handoff.md).
2. **Tự xem thay đổi.** Đọc `git status --short`, `git diff --stat`, `git diff`, `git diff --cached`. Mở riêng file chưa theo dõi. Nếu review PR đã commit, xác định base và head rồi xem `git diff <base>...<head>`. Tách diff PR khỏi working tree. Kiểm tra lệnh agent đề nghị trước khi chạy, nhất là script có side effect.
3. **Tự tính trước khi xem đáp án.** Với [bài bán lẻ](../examples/retail/README.md), tìm đơn gốc của r1 và quy đổi giờ p3. Đọc [phép tổng hợp](../examples/retail/aggregate.py) ở ba điểm chọn kênh, lọc thời gian và loại bản trùng. Hỏi agent giải thích khi cùng ID có số tiền khác. Tự kiểm tra test thực sự đi qua nhánh đó.
4. **Tạo một lỗi có chủ đích trên bản sao cô lập.** Đổi kênh bán sang kênh tiếp nhận. Dự kiến test tổng vẫn qua nhưng test oracle phải đỏ. Nếu không, yêu cầu thêm test kiểm theo kênh. Không sửa bản gốc đang được duyệt.
5. **Ghi kết luận của chính mình.** Dùng [phiếu review](../templates/dev-review.md). Sau khi agent sửa, đọc lại từng thay đổi so với phiên bản đã nhận xét và chạy lại ca từng thất bại. Chỉ đóng nhận xét có bằng chứng.

### Quyết định mẫu cho bài bán lẻ

Xem [phiếu đã điền cùng kết quả chạy](../examples/retail/evidence.md). Đối chiếu từng nhận xét với đúng phiên bản của file.

| Phạm vi | Dev có thể kết luận | Giới hạn |
|---|---|---|
| Bản trừ tiền theo kênh tiếp nhận | Chặn merge vì web và app sai 20.000 VND mỗi kênh | Tổng 180.000 vẫn đúng |
| Bản tính theo kênh bán, đủ các test fixture | Có thể duyệt phạm vi bài tập nếu đã tái hiện trên phiên bản đang xem | Chưa chứng minh nguồn thật đầy đủ |
| Đề xuất đưa vào warehouse | Chưa đủ bằng chứng phát hành | Cần chạy kiểm tra lỗi publish, quyền đọc, tải và rollback trong môi trường phù hợp |

## Vòng 1 · Kiểm tra ý định và bằng chứng

1. Đọc Spec và mô tả PR trước. Nói lại ai sẽ hành động, một dòng là gì, số nào được phép thay đổi, số nào phải giữ nguyên. Xác nhận đúng base, SHA của PR và trạng thái working tree trước khi tái hiện.
2. Chọn tiêu chí dễ làm đổi quyết định nhất. Tự tính trên 3–6 sự kiện, gồm một ngoại lệ. Dùng sổ đối chiếu, ví dụ do nghiệp vụ cung cấp hoặc cách tính khác với code. Kiểm tra nguồn gốc file expected và lịch sử chỉnh sửa nó.
3. Đối chiếu từng AC/NFR với [bảng bằng chứng](../.github/pull_request_template.md). So khóa thiếu/thừa, số dòng, tổng theo nhóm, chênh lệch và cửa sổ. Xem artifact có cùng SHA, tham số và dữ liệu hay không. Tách lỗi có từ bản gốc khỏi lỗi PR mới tạo.
4. Thử một biến thể sai trên bản sao cô lập. Ví dụ đổi dấu hoàn tiền, đổi `< end` thành `<= end`, hoặc chuyển một khoản sang kênh khác. Nếu test vẫn xanh, ghi rõ ca còn thiếu. Dùng [bài thực hành](../examples/retail/README.md) để thử ngay.

## Vòng 2 · Đi theo đường dữ liệu qua diff

| Vùng cần xem | Phản ví dụ | Bằng chứng cần thấy |
|---|---|---|
| Lọc thời gian, join | Mốc đúng 00:00, bảng tra có hai phiên bản cùng khớp | ID mỗi phía biên, số dòng và tổng trước/sau join |
| Khử trùng, cập nhật | Hai lần trả cho một đơn, hai bản sửa cùng timestamp | Khóa sự kiện, thứ tự chọn ổn định hoặc cách ly xung đột |
| Null và bắt lỗi | API lỗi bị đổi thành danh sách rỗng, giá thiếu thành 0 | Nhánh phân biệt thiếu/rỗng, số dòng loại và lý do |
| Ghi, retry, publish | Mất ACK, chạy lại, mất nguồn một vùng | Phân vùng bị chạm, trạng thái reader và checkpoint từng bước |
| Quyền và tài nguyên | Log cả payload, quét toàn lịch sử, thêm gói mới | Mẫu log đã che, query plan, số byte, lý do đổi lockfile |
| Khả năng bảo trì | Hàm mới lặp logic cũ, tham số tồn tại trong lời AI nhưng sai phiên bản | Call site thật, kiểm tra tương thích, cách rút gọn và test hành vi |

Thay đổi nhỏ có thể đọc toàn bộ diff ngay. Với PR lớn khó xác định tác động, yêu cầu tách theo hành vi kiểm chứng được. Đừng bỏ qua file cấu hình hoặc migration chỉ vì chúng ít dòng.

## Vòng 3 · Viết nhận xét có thể xử lý

- **Chặn merge** khi sai KPI, rò rỉ dữ liệu, nguy cơ ghi sai, hoặc tiêu chí bắt buộc cho PR bị FAIL hay NOT_RUN. Nêu điều kiện tái hiện, hậu quả và cách kiểm tra sau sửa.
- **Cần làm rõ** khi có hai cách hiểu làm thay đổi đầu ra. Đưa cả hai kết quả cho người chốt Spec. Ghi người phụ trách và hạn cho các kiểm tra chỉ có thể làm ở staging.
- **Gợi ý** cho đơn giản hóa hoặc cách đặt tên mà không thay đổi độ đúng. Để ý kiến về định dạng cho formatter nếu có.
- **Đồng ý merge** khi đủ bằng chứng bắt buộc ở giai đoạn này, rủi ro còn lại được nêu rõ và có người chịu trách nhiệm. Quyết định phát hành tách riêng nếu còn kiểm tra staging.

Ví dụ nhận xét trên dữ liệu mẫu:

> **Chặn merge · AC-02 · wrong.csv dòng 2–3.** Khoản hoàn 20.000 VND của đơn web bị trừ vào app. Tổng hai kênh vẫn là 180.000 VND nên test tổng không phát hiện. Đội vận hành sẽ điều tra nhầm kênh. Hãy kiểm tra ánh xạ kênh gốc và thêm ca kiểm tra web 80.000, app 100.000. Đính kèm lần chạy cho cả dữ liệu đúng và dữ liệu gán sai.

Nếu chưa thấy lỗi, ghi rõ phần đã kiểm tra, phần chưa chạy và rủi ro còn lại. Người duyệt tự đưa ra quyết định cuối.
