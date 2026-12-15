# Fast, Standard và Critical trên hai dự án · 15/12/2026

**Fast giảm thời gian trung bình 40,3% so với Foundation trước phân mức. Standard giảm lượng hướng dẫn nhưng chậm thêm 36,7%. Critical bắt đủ cả bốn ca bổ sung sát biên backfill.** Không đủ bằng chứng để kết luận cả bộ nhanh hơn.

[CSV 36 lượt](2026-12-15-workflows.csv) · [Quy trình chọn mức](../../playbooks/ai-dlc.md) · [Cách kiểm phục hồi](../../tools/README.md#kiểm-phục-hồi-cho-critical)

## So sánh trước và sau

Thời gian trung bình tính bằng giây. A không ghép Foundation, P dùng Foundation trước phân mức, B dùng phiên bản mới. Mỗi nhóm có hai lượt mỗi bài. Cột cuối so B với P.

| Mức | A | P | B | Ký tự hướng dẫn P → B | Thời gian |
|---|---:|---:|---:|---:|---:|
| Fast | 33,97 | 42,74 | 25,53 | 1.171 → 204 | −40,3% |
| Standard | 58,60 | 71,55 | 97,84 | 2.647 → 359 | +36,7% |
| Critical | 60,09 | 84,24 | 80,72 | 3.043 → 3.309 | −4,2% |
| Chung | 50,88 | 66,18 | 68,03 | 2.287 → 1.291 | +2,8% |

| Đề | A | P | B | Hai lượt B | Phát hiện A / P / B trên 8 |
|---|---:|---:|---:|---:|---|
| SF · Stock, ba mốc thiếu sớm nhất | 32,32 | 54,06 | 28,65 | 18,75 và 38,55 | Không chấm |
| LF · Lap, thông báo cấu hình lookback | 35,62 | 31,43 | 22,40 | 13,62 và 31,18 | Không chấm |
| SS · Stock, mốc riêng Binance và OKX | 63,68 | 83,09 | 116,14 | 135,63 và 96,64 | 8 / 8 / 8 |
| LS · Lap, loại JSON không hữu hạn | 53,53 | 60,01 | 79,54 | 73,03 và 86,04 | 8 / 8 / 8 |
| SC · Stock, chặn khóa Bronze thiếu hoặc null | 49,52 | 83,12 | 85,82 | 85,90 và 85,74 | 7 / 8 / 8 |
| LC · Lap, kiểm cửa sổ backfill | 70,66 | 85,36 | 75,61 | 76,69 và 74,53 | 8 / 8 / 8 |

| Kiểm tra ngoài phiên | A | P | B |
|---|---:|---:|---:|
| Ca đích và test agent | 34/34 | 38/38 | 41/41 |
| Ca ẩn | 96/96 | 96/96 | 96/96 |
| Hồi quy từ repo | 90/90 | 90/90 | 90/90 |
| Lượt lỗi bắt bằng assertion | 31/32 | 32/32 | 32/32 |
| Ca biên bổ sung của LC | 0/4 | 2/4 | 4/4 |

Tất cả agent báo test đích đỏ trước sửa, xanh sau một lần sửa source. Không có phiên cần sửa source lần hai nên chưa đo được khả năng phục hồi sau bản vá đầu tiên sai. 671 lượt test khi chấm ngoài phiên gồm 113 ca đích và test tự viết, 288 ca ẩn, 270 ca gốc. Số ca lặp trên cùng fixture không đại diện cho số yêu cầu độc lập.

## Kết quả cần xem khi review

- **Fast.** Dùng cho thay đổi cục bộ như giới hạn mẫu hiển thị, giữ tổng thiếu thật, hoặc sửa câu báo lỗi và giữ miền giá trị. Lượt SFP2 mất 86,58 giây so với 21,53 giây ở SFP1. Không nên dùng tỷ lệ trung bình này làm dự báo SLA.
- **Standard.** Không còn tự ghép cả skill. SS kiểm trên giao và hai hiệu tập khóa, LS kiểm cả bản cũ có JSON sai. B viết nhiều test hơn P nhưng cả hai bắt đủ 16/16. Chưa nên giảm test để chạy nhanh. Khi có sẵn bằng chứng hồi quy, tránh thực thi trùng và chuẩn bị đúng interpreter trước vòng tiếp theo.
- **Critical trên Stock.** Dùng thư mục tạm và PyArrow. Kiểm lô sai giữa chừng, giả lập lỗi os.replace, so byte file cũ và file tạm, xác minh dữ liệu và phiên bản sau retry, đo số lần gọi atomic_write khi replay. Cả sáu bản vá đều qua. Hàm recovery so ảnh chụp nội dung và phiên bản trong fixture. Không suy ra watermark ngoài writer. SCA1 bỏ sót biến thể xử lý bản cũ.
- **Critical trên Lap.** Mock ClickHouse trả một dòng sai giữa lô. Kiểm dừng trước ghi, retry, replay, dtype và không gọi DB đích khi backfill. Sau khi đọc diff, thử riêng chuỗi 0.999999999999999999 và 1.999999999999999999 cho [1,2). Cần từ chối chuỗi đầu, giữ chuỗi sau. Cả hai A và P1 làm tròn sai biên. B1, B2 và P2 dùng Decimal và xử lý đúng. Ca này do người chấm bổ sung sau khi đọc code, chưa chứng minh tác động nhân quả. Nguồn trả Float64 đã mất độ chính xác từ trước sẽ không khôi phục được phần đã mất bằng Decimal.
- **Chi phí.** Tổng độ dài hướng dẫn giảm 43,6% nhưng thời gian trung bình tăng 2,8% so với P. Agent không Foundation nhanh nhất tính chung. Ưu tiên Fast với sửa nhỏ, Standard cho thay đổi logic thông thường, Critical khi cần xác minh công bố và phục hồi. Không lấy thời gian đơn lẻ làm lý do hạ mức kiểm chứng.

## Phạm vi đo và cách kiểm lại

- Ngày 14–15/12/2026. Stock_Prediction `450dbc3`, laplaptech_pipeline `88400db`. Xuất bản sao từ Git, bỏ file môi trường và adapter agent, giữ AGENTS riêng của dự án sau khi bỏ phần liên kết Foundation. Mỗi phiên có thư mục riêng. Không đưa bản vá thử nghiệm về hai repo. Các đề là yêu cầu giả lập trên code thật.
- A nhận đề chung. P nhận thêm prompt của router ngay trước khi thêm ba mức và toàn bộ skill tương ứng. B nhận router mới và chỉ ghép skill khi load_skill bật. P là phiên bản chưa commit sau năm P0. Không so trực tiếp thời gian với vòng [sinh code một lượt](2026-12-14-p0-transfer.md) vì vòng này agent đọc repo, sửa và thực thi test.
- Sáu đề × ba nhóm × hai lượt. Chữ đầu S/L chỉ Stock/Lap, chữ thứ hai F/S/C chỉ mức. Ví dụ SCB2 là Stock Critical, router mới, lần hai. LFA1 bị gián đoạn do hết hạn mức, giữ nguyên artifact và chạy lại từ bản sạch với mã LFA3. Các lần thử hạ tầng CLI không truy cập được repo không tính điểm. Dùng agent riêng không kế thừa lịch sử hội thoại. Cùng đề, cùng snapshot qua kiểm hash. Các quy tắc máy và dự án có thể áp dụng chung cho mọi nhóm.
- Đo từ lúc agent đọc đề tới lúc agent tự dừng timer, gồm cả chờ shell, đôi khi đọc thêm test, thiếu pytest hoặc chờ tài nguyên. Tối đa ba agent đồng thời, có lượt ở hai ngày khác nhau. Không gồm chấm độc lập sau đó. Không có log token từng agent. Độ dài hướng dẫn là số ký tự Unicode thêm vào đề chung, không bao gồm nội dung agent đọc hay sinh. Không suy ra mức phí hoặc số token tiết kiệm.
- Đối chiếu manifest trước/sau để giới hạn diff. Chạy lại test_target, test_agent nếu có, tám ca ẩn mỗi lượt và test gốc. Stock dùng môi trường ci-venv với pytest lọc listing, reconciliation hoặc bronze và failure_before_replace. Lap dùng unittest BatchTests và ConfigurationTests. Phần chấm ngoài phiên không cộng vào thời gian agent.
- Đo khả năng phát hiện lỗi bằng test_agent của Standard và Critical. Dùng bốn biến thể mỗi đề trên bản tham chiếu, kiểm bằng suite ẩn rồi dùng mutation.audit để đếm assertion đỏ. Chọn biến thể khi chấm, thay biến thể chỉ gây exception trong đối chứng. Đây là kiểm tra bổ sung, không phải bài mù đăng ký trước. Không chấm mutation cho Fast vì không giao viết test. Các lần lặp dùng lại fixture.
- Bằng chứng cục bộ trong `tmp/liveab/native/<mã>/` gồm task.txt, repo, source.diff, checked.json, log kiểm tra và mut.json nếu có. Mã đo và snapshot nằm trong tmp, bị Git bỏ qua. CSV giữ hash đề và file nguồn đã sửa. Chỉ dùng fixture, mock hoặc Parquet tạm. PostgreSQL, ClickHouse, API thật, lịch và DAG đều NOT_RUN.
