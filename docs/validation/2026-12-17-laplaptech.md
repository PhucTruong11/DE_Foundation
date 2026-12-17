# LapLapTech · Từ 36 task tới dữ liệu người dùng nhìn thấy

Ngày 16–17/12/2026 · ClickHouse → PostgreSQL 16 → dbt → Streamlit. Airflow điều phối qua Docker. Các ngày dữ liệu dưới đây tính theo lúc server nhận event tại Việt Nam.

**Quyết định.** Giữ log và retry riêng từng model. Chỉ chạy song song khi các nhánh đã đủ điều kiện và còn tài nguyên. Trước khi công bố, kiểm đúng tập kết quả và phiên bản mà người dùng sẽ đọc. Một DAG thành công vẫn có thể đi cùng bộ lọc Today trống.

Các đường dẫn nguồn trỏ tới [bản LapLapTech được review tại ca3454d](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/docs/guides/testing.md#8-báo-cáo-kiểm-chứng-theo-ngày). Mã này lưu báo cáo từ nhiều thời điểm. Từng phép đo có baseline riêng. Đây là so sánh các cách triển khai pipeline, **không đo tác động nhân quả của việc bật Foundation cho agent**. [Thử nghiệm ngày 13/12](2026-12-13-laplaptech.md) chỉ dùng fixture.

## 1. Giảm bộ nhớ và công việc khi replay

Hai biến thể DAG 8 task trên PostgreSQL cô lập cùng đọc 800.570 event. Mỗi biến thể chạy full rồi replay một lần. Năm lượt đối soát lặp đo riêng trên Gold đã publish sau khi bỏ lượt làm nóng. [Điều kiện và kế hoạch truy vấn](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/docs/validation/streaming-replay-2026-12-16.md) · [Số liệu gốc](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/docs/validation/streaming-replay-2026-12-16.json).

| Phạm vi | Trước | Sau | Điều cần giữ khi áp dụng lại |
|---|---:|---:|---|
| Đỉnh RAM ingestion full | 1.991,9 MiB | 302,6 MiB | Đọc theo block, giữ kiểu và NULL. Chọn phiên bản thắng trên cả lô. Lỗi cuối lô không làm tiến mốc |
| Đối soát toàn lịch sử, trung vị | 9,604 s | 6,016 s | Tái sử dụng phép đếm, vẫn so khóa và KPI hai chiều. Kiểm sai dữ liệu dù tổng không đổi |
| Model Silver event, replay | 1,382 s | 1,084 s | Cận thời gian thô chỉ thu hẹp tập đọc. Giữ phép so chính xác và kiểm số dòng quét thực tế |
| Model Silver event, full | 18,810 s | 22,511 s | Chi phí dựng lại tăng. Cần cân theo tần suất full và incremental thực tế |

Lượt full đầu có tải nền khác. Bốn index tăng khoảng 66,7 MiB. Ở cả hai bản, replay 21 event cũ ghi 0 event Raw/Silver nhưng Gold vẫn thay 42.089 dòng. Riêng publish ở bản sau có trung vị 0,083 giây qua 5 lượt, chưa gồm chuẩn bị ứng viên và đối soát. Đừng gán mức tiết kiệm của một bước cho cả pipeline.

**Biên chưa giải quyết bằng replay.** Bản sửa ngoài lookback, chỉ backfill Raw khi Silver đã tiến mốc, hoặc event từng hợp lệ nay bị loại đều cần kiểm tra lại vùng phụ thuộc. Khóa writer không tự làm nhiều bảng trở thành một giao dịch.

## 2. Đổi tốc độ lấy khả năng retry

Đơn vị giây, trung vị 3 lượt mỗi ô trên đích thử riêng. Mỗi chuỗi nạp 800.546 event vào kho trống, replay, rồi mở rộng cửa sổ để thêm 24 event. Dùng 36 lượt so sánh. Tách 12 lượt chẩn đoán trước khi sửa lỗi tạo schema và một lần tiêm lỗi riêng. [Thiết kế phép đo](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/docs/validation/cosmos-36-2026-12-16.md) · [48 lượt và phiên bản release](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/docs/validation/cosmos-36-2026-12-16.json).

| Toàn DAG | 36 tuần tự | 36 song song | 36 song song + cache | 8 theo tầng | Giảm so với 36 tuần tự khi giữ 36 task |
|---|---:|---:|---:|---:|---:|
| Full | 373,568 | 236,511 | 218,232 | 148,018 | 41,6% |
| Replay | 319,167 | 196,320 | 184,757 | 95,193 | 42,1% |
| Thêm 24 event | 293,594 | 196,493 | 174,500 | 91,518 | 40,6% |

Gom tầng nhanh hơn nhưng phải retry cả tầng. Khi giữ 31 model, 5 task điều phối và 64 cạnh, bản có cache vẫn chậm hơn bản 8 task khoảng 94% ở replay. Mục tiêu chênh tối đa 20% chưa đạt. Chi phí tạo worker dùng lại và độ an toàn khi hủy truy vấn chưa được thử.

- **Khởi tạo.** Hai model cùng tạo schema trên kho trống làm một lượt cần 37 lần thực thi. Đưa bước chuẩn bị về một writer trước khi chia nhánh. Cả 18 lượt song song sau sửa chạy đủ 36 task mỗi lượt mà không retry. Thử lỗi một model riêng cho thấy chỉ một task phải chạy lần hai.
- **Cache.** So hai bản song song cùng cơ chế chuẩn bị, cache giảm thêm 5,9% ở replay. Dùng log xác nhận 279/279 lần chạy model dùng partial parsing. Bản sao cache và kết quả kiểm thử có điều kiện tái sử dụng khác nhau.
- **Thời gian.** Bảng trên đo toàn DAG. Riêng phần transform khi replay giảm từ 259,2 xuống 123,6 giây giữa hai bản 36 task tuần tự và song song có cache. Đo từ lúc model đầu bắt đầu đến lúc model cuối kết thúc để tránh cộng trùng thời gian chạy song song. Mỗi ô chỉ có ba mẫu, chưa đủ kết luận p95 hay SLA.

## 3. Quan sát khi triển khai

[Cặp replay ngày 16/12 trên cùng warehouse](https://github.com/PhucTruong11/laplaptech_pipeline/pull/51) có một lượt mỗi bên. Cả hai dùng 36 task, đọc 21 event và không ghi lại event ở Raw. Đối chiếu cả 700 ngày với nguồn.

| Đo trên Airflow | Trước | Sau | Chênh lệch |
|---|---:|---:|---:|
| Toàn DAG | 390,588 s | 160,650 s | −58,9% |
| Khoảng chạy 31 model | 331,740 s | 121,262 s | −63,4% |
| Task reconcile | 5,397 s | 6,942 s | +28,6% |

Manifest thực tế trước deploy chạy 36 task tuần tự dù source mặc định lúc đó gom 8 task. Bản sau chạy tối đa hai model độc lập và dùng cache. Cùng đợt có thêm index và bật dashboard. Vì thế không thể quy 58,9% cho cache. Task reconcile của một DAG thật và truy vấn đối soát lặp ở mục 1 khác phạm vi.

## 4. Build đạt nhưng công bố bị chặn

Ngày 17/12, lượt 07h chạy sau khi bật lại Docker, hoàn tất trong 180,77 giây **trước khi sửa kiểm tra dbt**. Ingestion đọc 214 event, bỏ qua 21 và thêm 193 của ngày 16/12. Tại thời điểm kiểm tra, nguồn chưa có event cho ngày 17/12. Dữ liệu khớp 701 ngày, 800.763 event, 92.611 phiên tính riêng từng ngày và 265.587 pageview. Tổng phiên theo ngày có thể đếm lại cùng một phiên qua nửa đêm.

1. Lần `dbt build` thủ công sau đó dùng Raw hiện có. Tệp kết quả có 31 model thành công, 47 test đạt và 1 exposure `no-op`. Điều kiện đúng 78 dòng từ chối 79 dòng, Gold vẫn giữ bản trước.
2. [Bản sửa](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/scripts/run_airflow_stage.py#L190-L222) kiểm trùng trước, chỉ loại đúng exposure dashboard khi trạng thái là `no-op`, rồi kiểm loại, tổng và trạng thái. Việc so 78 ID với manifest là kiểm tra độc lập ngoài runtime. Retry riêng `reconcile` trên cùng run thành công, vẫn khớp 701/701 ngày. [Test hồi quy](https://github.com/PhucTruong11/laplaptech_pipeline/blob/ca3454def7e9571b4814a92794b6762d10fb4d5a/tests/test_publication.py#L44-L74) · [Kết quả kiểm thử và CI](https://github.com/PhucTruong11/laplaptech_pipeline/pull/52).
3. Toolkit bổ sung [kiểm ID và trạng thái](../../tools/README.md#kiểm-artifact-dbt-build) cho cặp manifest và kết quả của cùng lệnh. Thử trên artifact **fixture** lưu ngày 17/12 cho thấy một ID ngoài dự kiến khi chưa cho phép exposure. Khi cho phép đúng ID, cả 31 model và 47 test khớp. Trên mẫu nhỏ, đổi ID test mà giữ tổng vẫn bị chặn. Kiểm này không tự chứng minh artifact là bản mới nhất.

**Khả năng phục hồi.** Trong một thử nghiệm cô lập khác ở mục 1, cố tình sai schema bảng thứ 12 khiến toàn bộ lần thay Gold rollback. Sau retry, phiên đọc đã mở thấy bản cũ, phiên mới thấy đủ 12 bảng mới. Kiểm cả quyền reader và trạng thái publish khi mất ACK. Với hệ không hỗ trợ giao dịch chung, cần thử cơ chế phiên bản tương đương trước khi đưa ra cam kết.

## 5. Lần sau áp dụng thế nào

Chọn một [bài theo dấu hiệu](../../library/README.md#từ-sự-cố-tới-ca-kiểm-tra). Dùng [R10–R15](../../templates/dev-review.md#checklist-pipeline) cho phần thực sự thay đổi. Khi báo cáo, phân biệt runner đã chạy, artifact đã kiểm, dữ liệu đã đối soát và điều người dùng nhìn thấy. Giữ cấu hình, số model và chính sách metadata của từng dự án ở repo đích.

Đợt tổng hợp này đọc lại báo cáo và artifact đã lưu, không chạy thêm DAG, không dùng số liệu mẫu thay cho quan sát vận hành và không sao chép dữ liệu dự án vào toolkit.
