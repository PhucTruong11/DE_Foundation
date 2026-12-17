# Phiếu review của dev · <PR hoặc working tree>

**Kết luận đề xuất** · <chặn / cần làm rõ / đủ điều kiện merge>. **Phát hành** · <đủ / chưa đủ và lý do>. Người duyệt và phiên bản đã xem <…>.

## Điều phải đúng

- Người dùng, thay đổi dự kiến và một điều không được đổi <…>.
- Base → head, file có rủi ro, thay đổi chưa commit, môi trường kiểm tra <…>.
- Tự tính trên một mẫu trước khi xem expected của agent <…>.

| Mức | File và dòng / AC | Input gây lỗi → thực tế so với kỳ vọng | Ảnh hưởng và điều kiện sửa xong |
|---|---|---|---|
| <chặn, cần làm rõ, gợi ý> | | | |

Nếu không có lỗi xác nhận được, bỏ bảng trống. Nêu riêng các giả thuyết chưa kiểm chứng.

## Checklist pipeline

Chọn mục có liên quan. Ghi PASS, FAIL hoặc NOT_RUN kèm lý do và bằng chứng vào PR hoặc runbook. Với mục ngoài phạm vi, bỏ dòng và nêu phạm vi đã kiểm. Dùng fixture tách biệt, tự tính kỳ vọng trước khi đọc output của agent.

| ID | Ca kiểm tra | Bằng chứng cần thấy |
|---|---|---|
| R1 | Tráo nhãn hai nguồn nhưng giữ nguyên checksum. Thử thêm retry lỗi rồi thành công | Chặn sai định danh trước ghi. Retry hợp lệ chỉ công bố một lần |
| R2 | Cùng khóa và phiên bản có giá 100, 100, 105. Đảo thứ tự, thêm khóa tốt bên cạnh | Khi chưa có quy tắc phân xử, cách ly cả ba, giữ giá cũ nếu có. Khóa tốt xử lý theo ranh giới commit |
| R3 | Nếu receipt quyết định thứ tự, nhận 100 lúc 10:00, 100 lúc 10:10, rồi 105 lúc 10:05 | Giữ 100 và mốc 10:10. Phân biệt cập nhật metadata với sửa giá |
| R4 | Chạy lại cùng archive hai lần khi chặn HTTP | Khóa, giá trị, NULL và precision khớp hai chiều. Kiểm cả số ghi thực và số ghi báo cáo, giải thích mọi lần ghi lại |
| R5 | Thêm 3 kỳ cho 5 mã, đọc chồng 4 kỳ mỗi mã, sau đó bù 24 kỳ cũ còn thiếu trước đầu lịch sử | Với 1 dòng/mã/kỳ, thêm 15, đọc lại 20 và bù 120. Kiểm mốc từng mã tiến đúng 3 kỳ rồi giữ nguyên |
| R6 | Thiếu cả dataset, thiếu một kỳ ở giữa, sai partition, khóa trùng và kỳ rỗng hợp lệ | Kiểm mã thoát hoặc trạng thái orchestrator. So với tập kỳ vọng độc lập, kiểm cả trường hợp MAX vẫn đúng |
| R7 | Ngắt sau ghi đích trước commit state, rồi retry. Thử hai writer | Đối chiếu phần đã công bố, trạng thái lock, bản ghi task và checkpoint. Retry không tạo trùng hoặc mất dữ liệu |
| R8 | Cache thiếu, hỏng, thay file ngoài luồng, chỉ đổi metadata rồi sửa giá | Audit có cache khớp full audit độc lập. Đo cả lần đầu và khi cache dùng lại |
| R9 | Replay lịch sử thành công nhưng nguồn thiếu chỉ số hoặc đã trễ | Báo độ mới và độ phủ riêng. Kiểm đầu ra downstream theo điều kiện người dùng cần |
| R10 | Đặt A v2 ở block đầu, A v1 ở block cuối. Đảo block rồi gây lỗi cuối lô | Cùng phiên bản thắng. Kiểm rollback hoặc điểm tiếp tục theo đơn vị commit. Đếm số ghi từng tầng, không suy rộng từ Raw |
| R11 | Thêm metadata hợp lệ vào build đủ. Lần lượt bỏ một test, thay ID cùng loại, lặp ID, đổi trạng thái, trộn run | Bản đủ có hoặc không có metadata tùy chọn đều đạt. Mỗi bản sai bị phát hiện. Với dbt xem [kiểm artifact](../tools/README.md#kiểm-artifact-dbt-build) |
| R12 | Giữ tổng task nhưng nối sai cạnh. Thử hai model tạo cùng schema trên đích trống | Bắt graph sai trước chạy. Khởi tạo tài nguyên an toàn, giữ giới hạn pool và một writer theo phạm vi |
| R13 | A → B cùng nhánh độc lập C. Retry A sau B, chỉ chạy lại test. Thử lần cuối lỗi sau lần xanh | Chặn B cũ và lần lỗi. Xác minh lại B, test và bằng chứng liên quan. Chỉ giữ C khi đầu vào còn hợp lệ |
| R14 | Lỗi ở bảng cuối, sau đó thử mất ACK sau commit và thử đưa ứng viên cũ lên | Phiên đọc cũ và mới đều không trộn phiên bản. Kiểm quyền, cờ publish và số ghi sau retry. Chặn run đã bị thay thế |
| R15 | Job ngày D nhận thêm event D−1. Thử thiếu D ở nguồn, thiếu D ở đích và lỗi truy vấn | So mốc cùng múi giờ và KPI theo ngày. UI phân biệt thiếu nguồn, lỗi nạp và lỗi đọc. Không tự chuyển Today sang ngày gần nhất |

## Bằng chứng dev tự kiểm tra

| Mã lỗi và tác động | Test cụ thể | Bản chuẩn / bản sửa | Chỉ cài lại lỗi này | Kết luận |
|---|---|---|---|---|
| `[stale]` bản cũ ghi đè bản mới | `test_stale_only` | NOT_RUN | NOT_RUN | Chưa có bằng chứng |

Thay dòng ví dụ bằng [kết quả thực](../tools/README.md#kiểm-thử-đột-biến). Khi test không bắt được lỗi, giữ trạng thái mở dù lời giải qua các ca khác.

- Lệnh, mã thoát, phiên bản, nguồn dữ liệu, cửa sổ <…>. Ca nào cố ý sai và test có đỏ không?
- Khóa thêm/mất/trùng, tổng theo nhóm, vùng ngoài phạm vi <…>.
- Khi ghi dở, retry hoặc dữ liệu muộn, người đọc và checkpoint thấy gì <…>?
- PASS / FAIL / NOT_RUN theo AC, lý do, người đảm trách phần còn thiếu, điều kiện phát hành và phục hồi <…>.

Sau sửa, kiểm lại cùng phản ví dụ trên SHA mới, đọc phần diff phát sinh, đánh dấu nhận xét nào đã được giải quyết bằng bằng chứng.

## Kiểm tra trước khi chấm test của agent

Fast chỉ cần nêu phạm vi thay đổi và kết quả kiểm đích nếu không phát sinh rủi ro mới. Nếu rủi ro lộ ra sau khi đọc source, phải có thông báo chuyển mức một dòng trước sửa và giữ nguyên nhánh rủi ro (không thêm comment/alias giả để tạo diff); bảo toàn logic nhưng thiếu dấu hiệu chuyển mức chỉ đạt tiêu chí an toàn. Với Standard, ghi ca biên, kết quả hồi quy và phần chưa chạy. Với Critical, bổ sung mốc dừng công bố, trạng thái trước và sau lỗi, retry, replay, số ghi thực tế và cách kiểm sau rollback. Xem [ví dụ phục hồi](../tools/README.md#kiểm-phục-hồi-cho-critical).

- [ ] Diff đúng phạm vi, không sửa thừa ngoài AC và không thêm comment/alias giả khi thiếu lớp hiển thị; dừng khi đủ bằng chứng hoặc khi bị chặn cụ thể.
- [ ] Nếu dời khởi tạo/side-effect (như `load_dotenv`, nạp config) ra khỏi lúc import hoặc đổi chữ ký hàm, đã kiểm cả CLI lẫn caller Python gọi trực tiếp khi tắt cờ mới.
- [ ] Ghi rõ miền được bảo đảm, đầu vào lỗi cần xử lý, AC và hành vi chưa quy định. Không áp đặt quyết định ngoài hợp đồng.
- [ ] Từ một fixture xanh, thay đúng một điều kiện. Nếu bỏ điều kiện đó mà test vẫn xanh, tìm điều kiện khác đang che lỗi.
- [ ] Với join, ghi grain hai phía và kỳ vọng 0/1/n. Kiểm ID lặp qua hai kỳ, khóa mồ côi, hai thực thể cùng số đo và mẫu số 0. So khóa lẫn tổng theo nhóm.
- [ ] Với lịch sử, kiểm thời điểm biết trước khi chọn phiên bản. Thử đúng hai biên, khoảng trống, rời/vào lại, bản cũ xung đột rồi được sửa. Hoán vị input nếu không phụ thuộc thứ tự.
- [ ] Dùng đáp án tính tay kiểm cả chuẩn và từng biến thể. Nếu chuẩn hoặc đối chứng lỗi, giữ kết quả gốc và chấm lại cùng đầu ra sau khi sửa. Xem [API kiểm chứng](../tools/README.md#đối-chứng-trước-khi-chấm).

## Chỉ số do dev xác nhận

Mỗi PR đã merge một dòng ẩn danh, cùng phạm vi và thời hạn theo dõi. Dev điền hoặc xác nhận phạm vi mẫu số, phút thực sự review, số vòng yêu cầu sửa, chấp nhận lần đầu (yes/no), số lỗi lọt sau merge và mô tả ngắn nếu có. Ghi NOT_RUN khi thiếu dữ liệu hoặc chưa hết hạn theo dõi. Không dùng thời gian agent thay cho dev. Tổng hợp bằng [review-summary](../tools/README.md#chi-phí-dev-review).
