# Viết code vừa đủ và kiểm chứng theo mục tiêu

Áp dụng có chọn lọc cách đơn giản hóa của Ponytail 5.4.0 và cách lập kế hoạch, TDD, điều tra lỗi, xác minh của Superpowers (bản tham khảo 0722921d). Dùng được khi agent chỉ đọc Markdown. Đây là quy ước DE cá nhân, không bật plugin toàn máy.

## Từ plan qua code đến review

Quy tắc sau dùng được cho mọi agent. Một lần thu thập bằng chứng phục vụ cả hai cách làm. Không tự cài plugin, tạo bộ tài liệu con, chia agent, tạo nhánh hoặc commit theo từng bước.

| Bước được giao | Superpowers cho DE | Ponytail cho DE | Bàn giao tối thiểu |
|---|---|---|---|
| Plan | Chốt quyết định, AC và ví dụ phản chứng trước khi chọn thiết kế. Tách bước có thể nghiệm thu độc lập | Tìm đường hiện hữu, bỏ lớp và tham số chưa có nhu cầu. Nêu điều giữ nguyên | Mỗi AC có file, đầu vào, kỳ vọng, cách kiểm và điểm dừng. Chờ quyết định chỉ khi đề bài yêu cầu hoặc thiếu quyền |
| Code | Lần theo dữ liệu tới bước đầu sai. Bug cần lỗi tái hiện đúng nguyên nhân, sau đó kiểm lại trên bản sửa | Sửa tại gốc, kiểm cả caller và consumer. Giữ kiểm tra biên, lỗi, quyền và khả năng khôi phục | AC, diff nhỏ, lệnh, kết quả đỏ/xanh, giới hạn và rủi ro còn lại |
| Review | Lượt một so đúng yêu cầu và phạm vi. Lượt hai kiểm lỗi và chất lượng bằng kỳ vọng độc lập. Kiểm chứng cả phản hồi reviewer trước khi sửa | Loại nhận xét thuần sở thích. Chỉ giữ lỗi có tình huống thật hoặc rủi ro có căn cứ, nêu cách sửa nhỏ nhất | Ưu tiên theo tác động, file/dòng, input, sai khác, hậu quả, test còn thiếu. Không tự sửa khi chỉ được review |

**Theo mức (điều chỉnh Superpowers và Ponytail theo tác động).**
- **Fast:** Đọc đúng chỗ, sửa cục bộ, kiểm test đích/diff rồi dừng; bỏ TDD đa vòng và không tự cài lỗi thử test.
- **Standard** (gồm cả `preview`/`dry-run` thuần): Dùng chung một bảng AC từ Plan → Code → Review. Một vòng TDD gọn (1 test đỏ tối thiểu trước sửa, rồi viết đủ ca biên, hồi quy và kiểm caller trực tiếp); **không đọc lại tệp chưa đổi, không chạy lặp cùng bộ test đã xanh và không tự cài lỗi thừa (self-mutation)** khi test đã có phản ví dụ biên rõ ràng (chỉ thử tối đa 1 biến thể rủi ro cao nếu nghi assertion chưa bảo vệ được logic).
- **Critical:** Giữ đầy đủ Superpowers và đối soát theo khóa, quyền, công bố, lỗi giữa chừng, retry, replay và mutation theo mã rủi ro. Nạp đúng skill theo từng bước đang làm, không nạp toàn bộ ngay lượt đầu.
- Khi chỉ lập kế hoạch, mô tả cách kiểm. Khi chỉ review, kiểm bằng chứng sẵn có và thử độc lập được phép. Giữ nguồn và runtime nguyên trạng ở cả hai bước.

**Ví dụ AC1.** Một đơn có hai dòng hàng, thu 100 và hoàn 15. Plan dự kiến 85 theo đơn. Code tái hiện 170 do join chéo rồi gộp giao dịch trước join. Review thêm hai giao dịch hợp lệ cùng giá trị để bác cách chữa bằng `SUM(DISTINCT amount)`. Nếu chỉ được giao review, dừng ở phát hiện và ca hồi quy.

## Chọn cách làm

| Loại việc | Trước khi sửa | Dừng khi |
|---|---|---|
| Tài liệu, cấu hình nhỏ | Đọc người dùng trực tiếp và vị trí tác động; link rõ đích chỉ kiểm đường dẫn/tồn tại (hoặc heading nếu có anchor) | Ví dụ hoặc cấu hình được kiểm tra, giữ default/kiểu lỗi/validation, diff sạch, dừng ngay không refactor thừa |
| Bug | Tái hiện đầu vào lỗi, lần theo caller tới bước đầu tiên sai | Test đỏ vì đúng lỗi (tách lỗi hạ tầng khỏi lỗi logic), xanh sau sửa, ca hợp lệ cũ còn đúng |
| Hành vi mới | Lấy ví dụ tính tay, hợp đồng, ranh giới đọc/ghi, AC | Mỗi AC bắt buộc có bằng chứng hoặc nêu rõ chặn |
| Refactor | Đóng băng output và lỗi mong đợi trên fixture trước | Không đổi grain, giá trị, thứ tự cần thiết, lỗi và tác dụng phụ |
| Tối ưu | Đo bản gốc và cô lập nút thắt | [Đạt mục tiêu và bảo toàn đúng đắn](../skills/de-performance/SKILL.md); với replay phải chứng minh không ghi dòng không đổi, persist thay đổi hợp lệ, không lùi mốc, không mất dữ liệu, kiểm lỗi/phục hồi và đối soát |

## Điều kiện dừng và phạm vi

- Trước khi sửa, chốt đầu ra, điều giữ nguyên, test tối thiểu và điều kiện dừng (việc Fast có thể giữ ngay trong ngữ cảnh, không tạo tài liệu thừa).
- **Caller trực tiếp và tương thích ngược:** Khi dời khởi tạo hoặc side-effect (như `load_dotenv`, đọc cấu hình, khởi tạo client) ra khỏi lúc import hoặc đổi entrypoint (ví dụ thêm `--preview`/`--dry-run`), bắt buộc kiểm mọi caller trực tiếp ngoài CLI (script/module import hàm trong repo). Đặt khởi tạo ở hàm thực thi chung (như `run_pipeline`) thay vì chỉ đặt ở `main()`, và kiểm ít nhất một ca gọi trực tiếp khi tắt cờ mới.
- Thông báo lỗi cấu hình cục bộ chỉ sửa đúng nội dung, giữ nguyên default, điều kiện validation và kiểu exception; chạy test đích, kiểm diff sạch rồi dừng.
- Nếu phát hiện vị trí đích không có lớp hiển thị mà chạm state, watermark hoặc hợp đồng SQL vật lý, dừng nhánh rủi ro đó, giữ nguyên mã gốc, **không thêm comment hoặc alias chỉ để tạo diff**; tìm lớp hiển thị được phép hoặc nêu rõ phần mục tiêu chưa đạt và điều cần chốt.
- Không sửa ngoài phạm vi, không tự nhận PASS khi thiếu bằng chứng. Khi test đỏ, phân biệt lỗi hạ tầng với lỗi logic; chỉ lặp tiếp khi có giả thuyết mới kiểm được. Khi vòng test xanh cuối cùng đã phủ AC, caller trực tiếp và diff sạch (không còn chỉnh sửa sau đó) thì dừng ngay và bàn giao gọn.

## Ponytail trong code DE

1. Kiểm tra code hiện hữu đã làm được chưa. Lần theo cả nơi gọi, schema, fixtures, kiểm tra, tài liệu và consumer. Sửa tại chỗ định nghĩa hành vi, tránh thêm một lớp chuyển tiếp chỉ để thay tên.
2. Ưu tiên mẫu chung của dự án, tiếp theo là nền tảng và thư viện chuẩn, rồi dependency đã khóa. Nếu cần gói mới, ghi phần không thể đáp ứng, chi phí triển khai, rủi ro và test tương thích.
3. Giữ luồng thẳng, đặt tên theo grain và đơn vị như `net_vnd`, `event_at_utc`. Tách hàm nếu có một quy tắc có thể kiểm thử riêng. Tránh lớp cơ sở và cấu hình dự phòng khi chưa có trường hợp dùng.
4. Giữ nguyên kiểm tra đầu vào, quyền, timeout, xử lý lỗi, audit và rollback. Không rút gọn bằng bắt mọi lỗi rồi trả rỗng, bỏ validation, mất precision hoặc xóa logging sự cố. Mã ngắn vẫn phải giải thích được khóa và biên ngày.
5. Khi phải chấp nhận giới hạn, ghi ở nơi phát sinh kèm điều kiện thay thế. Ví dụ phép so CSV nạp vào RAM chỉ dành cho fixture nhỏ. Với bảng thật, chọn đối soát có lọc phân vùng.

## Superpowers trong một bước triển khai

1. **Khám phá** · Chốt điều cần đúng và điều không được đổi. Nếu hai cách hiểu cho hai KPI khác nhau, tính cả hai trên một mẫu rồi xin quyết định về phần còn mơ hồ. Không chặn phần đã rõ.
2. **Lập kế hoạch** · Mỗi bước có AC, đường dẫn, test, dữ liệu vào, kỳ vọng, giới hạn và điều kiện hoàn tác. Dùng [mẫu](../templates/goal-plan.md) khi có nhiều bước.
3. **Đỏ** · Thêm một test hành vi nhỏ. Chạy và đọc lỗi. Lỗi import, sai đường dẫn hoặc dịch vụ không khả dụng không chứng minh đã tái hiện lỗi nghiệp vụ.
4. **Xanh** · Thay đổi nhỏ nhất giải quyết ca lỗi cho cả phạm vi. Chạy lại test mục tiêu, ca biên, rồi tập hồi quy liên quan. Nếu phải đổi đáp án chuẩn, chỉ ra quyết định nghiệp vụ thay đổi và ai xác nhận.
5. **Dọn** · Bỏ trùng, kiểm tra caller và chạy lại. So diff với kế hoạch. Không gộp format toàn repo và thay đổi hành vi. Không tự commit chỉ vì một bước đã xanh.
6. **Xác minh** · Chạy lệnh mới trên đúng phiên bản. Đọc mã thoát, số test chạy/bỏ qua, đầu ra thực và thay đổi ngoài ý muốn. Phân biệt code sẵn sàng review với dữ liệu đã sẵn sàng sử dụng.

## Khi sửa mãi vẫn lỗi

Giữ input và phiên bản cố định. Viết một giả thuyết có thể bác bỏ. Quan sát từng ranh giới nguồn → chuẩn hóa → join → tổng hợp → publish và tìm điểm đầu tiên sai. Thay một biến mỗi lần. Nếu nhiều lần thử không tạo bằng chứng mới, quay lại hợp đồng, ví dụ tối thiểu và giả định hệ thống. Không tăng retry cho lỗi logic.

**Ví dụ** · Nhiều dòng sau join có thể do hai phiên bản dimension cùng hiệu lực. Đếm số bản khớp trên từng khóa fact và kiểm tra khoảng hiệu lực. Chốt quy tắc xử lý chồng lấn trước khi sửa. Thêm `DISTINCT` cuối truy vấn có thể che nhân bản hoặc gộp giao dịch hợp lệ.
