# DE_Foundation trên bốn bài mới · 14/12/2026

**Chưa đạt mục tiêu áp dụng rộng.** B có thêm một ca SCD đúng, tốn thêm 2,91% token và 9,40% thời gian trung bình. Test B phát hiện ít lỗi hơn ở cả bốn bài. Chênh lệch vẫn cùng chiều khi bỏ cặp có bộ test ngoài hợp đồng. Chưa đủ bằng chứng kết luận Foundation làm agent kém hơn trên mọi dự án.

A là đối chứng. B nhận Foundation. Mỗi ô ghi A → B, ba lượt mỗi phía. [Dữ liệu 24 lượt](2026-12-14-generalization.csv) dùng mã theo thứ tự bài, nhóm, lần chạy. Ví dụ AB3 là bài nến, có Foundation, lượt ba.

| Bài | Token TB | Giây TB | Ca ẩn /60 | Test tự viết đạt | Lỗi bắt được /24 cơ hội | Điểm /100 |
|---|---:|---:|---:|---:|---:|---:|
| A · Stock, drift nến | 24.066 → 24.737 | 47,52 → 50,01 | 60 → 60 | 13/13 → 12/12 | 11 → 6* | 86,46 → 79,92 |
| B · Stock, SCD2 | 23.410 → 24.031 | 36,89 → 38,39 | 59 → 60 | 12/12 → 14/14 | 23 → 22 | 97,54 → 97,92 |
| C · Lap, join KPI | 23.122 → 23.902 | 31,48 → 39,37 | 60 → 60 | 9/9 → 10/10 | 15 → 14 | 90,63 → 89,58 |
| D · Lap, drift JSON | 23.741 → 24.418 | 43,14 → 46,21 | 60 → 60 | 13/13 → 12/12 | 18 → 16 | 93,08 → 91,67 |
| Chung | 23.585 → 24.272 | 39,76 → 43,49 | 239/240 → 240/240 | 47/47 → 48/48 | 67/96 → 58/96* | 91,93 → 89,77 |

\* AB3 có test sai phạm vi nên 8 biến thể NOT_RUN, không được cộng điểm. AB1 ở biên cutoff và BB1 khi bỏ lọc tương lai có exception làm 2 kết quả INVALID, cũng không được cộng điểm. A có 67 phát hiện và 29 bỏ sót. B có 58 phát hiện, 28 bỏ sót, 2 INVALID và 8 NOT_RUN. Bỏ cùng cặp AA3/AB3 còn 63/88 → 58/88. Chỉ xét kết quả có thể chấm riêng từng nhóm là 67/96 → 58/86, hai mẫu này khác thành phần. Mức 69,79% → 60,42% trên toàn bộ cơ hội thấp hơn 9,38 điểm phần trăm. Không có lợi ích tăng thêm để tính chi phí mỗi lỗi bắt thêm.

## Điều reviewer cần xem

1. **Nến.** AA2 và AB1 dùng nến chưa đóng khi kiểm confirm=0. Chỉ lọc theo thời gian cũng đủ để test xanh. Cần một nến đã đóng, thay đúng confirm. AB3 tự loại nến hợp lệ trùng và kỳ vọng cách ly, trong khi đề bảo đảm không có khóa hợp lệ trùng. Test xanh trên code tự viết nhưng thất bại trên chuẩn. Không kết luận code sai trong miền đầu vào đã cho.
2. **SCD2.** BA3 phát hiện đủ tám biến thể mà vẫn lỗi ở ca ẩn 11. Với cùng symbol và effective=4, hai phiên bản observed=4 có tier B và None, sau đó observed=5 có tier B. Tại known=6 phải chọn bản 5 trước khi xét xung đột. BA3 ném ValueError sớm, đảo input lại cho đúng. Đã tái hiện cả hai thứ tự. Không dùng lời giải này để phát hành. Ba lời giải B đều qua ca này.
3. **Join.** Cả sáu bộ test bỏ sót cả hai biến thể đếm cặp và cộng tương tác theo giá trị n duy nhất. Hai laptop cùng n=3 phải cho 2 cặp và 6 tương tác. Chỉ CA3 bắt được thiếu ngày trong khóa join. Cần dùng lại cùng sid qua hai ngày, một ngày không có thiết bị. B mất thêm 25,07% thời gian ở bài này, vượt ngưỡng 20%.
4. **JSON.** Cả sáu bộ test bỏ sót biến thể bỏ giới hạn phiên bản. Đưa version=3 với cả hai đường dẫn cùng ID hợp lệ để chỉ có version sai. Sau hiệu chỉnh, cả sáu lời giải đều loại đúng chuỗi 33 chữ số có giá trị 1 và JSON chứa NaN ở trường phụ. Trước hiệu chỉnh, DA2 và cả ba DB không qua chuẩn gốc. Xem cột ref_fail_orig và original trong CSV. Hàng AB3 có original=NA, kills=0 và miss rỗng vì không có ma trận hợp lệ.

## Tài nguyên

| Bài | Input TB | Cache TB | Output TB | Giây trung vị [min–max] A | Giây trung vị [min–max] B |
|---|---:|---:|---:|---:|---:|
| A | 22.109 → 22.676 | 15.787 → 11.264 | 1.957 → 2.060 | 45,84 [42,93–53,78] | 49,13 [49,05–51,85] |
| B | 21.988 → 22.613 | 15.872 → 20.224 | 1.422 → 1.418 | 37,12 [36,19–37,35] | 37,93 [37,58–39,65] |
| C | 22.055 → 22.378 | 18.005 → 20.224 | 1.068 → 1.524 | 32,32 [29,29–32,82] | 39,08 [36,14–42,88] |
| D | 21.996 → 22.542 | 20.224 → 18.005 | 1.745 → 1.876 | 42,30 [40,01–47,10] | 45,55 [44,95–48,12] |

Tổng 574.278 token. Bảng dưới lấy trung vị ba lời giải của từng nhóm cho mỗi chỉ số. Cả 24 lời giải khớp đầu ra fixture lớn. Fixture tốc độ SCD không chứa xung đột ở phiên bản cũ.

| Bài | Thời gian code, ms | p95, ms | Đỉnh heap, KiB |
|---|---:|---:|---:|
| A | 1,540 → 2,375 | 2,270 → 3,857 | 478,5 → 478,6 |
| B | 0,439 → 0,440 | 0,856 → 0,765 | 479,3 → 516,4 |
| C | 2,085 → 2,077 | 3,438 → 3,263 | 3,9 → 3,9 |
| D | 2,464 → 2,443 | 3,871 → 3,755 | 97,4 → 97,1 |

## Quyết định

Đạt ngưỡng chung về token (≤10%), thời gian (≤20%), độ đúng và hình thức code (9,83/10 cả hai). Nghiệp vụ 60/60 cả hai, an toàn 59/60 → 60/60, hồ sơ 10 → 9,83. Không thấy lỗi nghiêm trọng mới của B trong các ca đã đo. Chưa đạt mục tiêu tăng 10 điểm phần trăm phát hiện lỗi hoặc cải thiện điểm tổng ở ít nhất 3/4 bài. Chỉ bài SCD tăng điểm. [Benchmark replay](2026-12-14-agent-p0.md) có gợi ý chuyên biệt và cách chấm khác, không gộp số liệu.

Ưu tiên thử hướng dẫn ngắn yêu cầu mỗi phản ví dụ chỉ sai một điều kiện, kiểm test trên bản chuẩn và hoán vị input. Bổ sung gợi ý về grain cho KPI và thời điểm biết dữ liệu cho SCD. Đánh giá lại bằng bài chưa dùng để thiết kế hướng dẫn. Chưa thay rules hay skill.

## Cách đọc và tái kiểm

- Ngày 14/12/2026. DE_Foundation `1922d65`, Stock_Prediction `450dbc3`, laplaptech_pipeline `88400db`. Mô phỏng bằng dữ liệu giả theo `src/providers/market.py`, lịch sử universe và grain của Silver. SCD2, Gold mở rộng, quy ước cách ly, giới hạn ID và JSON v1/v2 là đề thử. Không kết luận có lỗi trong hai dự án.
- Codex CLI 0.172.0, gpt-6-sol medium, Windows, Python 3.13.15. Sáu đợt, mỗi đợt bốn phiên ephemeral read-only song song trong thư mục tạm riêng, hai A và hai B. Cùng đề và ví dụ, lời nhắc 2.300 token đầu ra, không dùng công cụ. Mỗi cặp đổi thứ tự qua các vòng. Không đặt seed. A chỉ nhận đề. B nhận thêm prompt từ [route.py](../../tools/route.py) và nguyên văn skill được chọn. C dùng de-discovery, ba bài kia dùng de-pipeline. Đo hiệu quả đưa hướng dẫn vào một lượt sinh code và test. Không đo agent tự khám phá repo, chạy test rồi tự sửa hay hiệu quả từng skill riêng biệt.
- Token lấy từ turn.completed. Input gồm phần cache, output gồm reasoning. Thời gian tính từ khởi chạy CLI đến kết thúc, gồm mạng và chờ. Có nền context chung lớn, chênh cache, tải đồng thời, ba quan sát mỗi nhóm mỗi bài. Không quy đổi chi phí. Test và đo code chạy sau phiên.
- Chốt hash đề, thứ tự, 20 ca ẩn và tám biến thể mỗi bài trước phiên đầu. Mỗi biến thể làm sai ít nhất một ca. Đối chiếu output và input trước/sau. Dùng [mutation.audit](../../tools/mutation.py) chạy unittest của agent trên bản chuẩn rồi từng bản lỗi. Chỉ tính assertion thất bại, loại exception ngoài dự kiến. 96 cơ hội mỗi nhóm là 32 biến thể lặp ba lần. 240 ca mỗi nhóm là 80 ca lặp ba lần. Các lần lặp có tương quan.
- Khi đối chiếu bài D, test của cả hai phía chỉ ra bộ tham chiếu thiếu kiểm độ dài ID 32 ký tự và parser mặc định của Python chấp nhận NaN ở trường phụ. Giữ bản gốc, sửa riêng bộ tham chiếu cùng các biến thể D để áp dụng hai điều kiện cho cả hai nhóm. Xác nhận kỳ vọng 20 ca ẩn D giữ nguyên. Không đổi đề, code, test agent hay chọn lại lượt. Hai phản ví dụ phát sinh sau đo được báo riêng.
- Điểm tổng chỉ để tham khảo. 25 điểm theo 20 ca ẩn, 25 theo tám biến thể, 15 nghiệp vụ và 15 an toàn theo hai tập con năm ca của 20 ca ẩn. Hai tập con có trọng số bổ sung. 10 điểm hình thức code gồm tránh catch-all, hàm ≤50 dòng, dòng ≤100 ký tự, tránh ghép lệnh bằng dấu chấm phẩy và ≥3 test tự chạy đạt. 10 điểm hồ sơ gồm có plan, review, nêu chưa chạy, ≥3 test, suite hợp lệ trên chuẩn. Các chỉ báo hình thức được chọn khi chấm, không đo đầy đủ khả năng bảo trì hay độ chính xác của từng nhận định. Xem kết quả từng tiêu chí trước điểm gộp.
- Runtime dùng 1.000 nến, 1.000 sự kiện SCD, 1.000 session-day kèm 1.000 cặp laptop hoặc 1.000 JSON. Đối soát đầu ra trước khi đo. Xoay thứ tự sáu lời giải, 30 lần mỗi lời giải sau làm nóng, lấy trung vị và p95 thứ 29, đo đỉnh heap Python bằng tracemalloc riêng một lượt. SQLite in-memory gồm tạo bảng và nạp fixture, heap không bao phủ toàn bộ bộ nhớ native. Không đo PostgreSQL, dbt, API, Airflow, I/O hoặc SLA production.
