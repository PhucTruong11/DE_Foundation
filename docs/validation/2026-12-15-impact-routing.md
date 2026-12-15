# Điều phối theo tác động · 15/12/2026

**V3 đạt mục tiêu thời gian, còn thiếu 2,57 điểm phần trăm so với mục tiêu giảm token.** So với P trong cùng đợt, B giảm 21,07% thời gian, 12,43% tổng token, 28,43% input chưa cache và 13,33% lượt gọi công cụ trên 12 lượt việc nhỏ mỗi nhóm. So với A, B giảm 5,69% thời gian và 8,64% tổng token. B đúng 12/12, không sửa ngoài phạm vi. B cũng nâng Fast → Critical và giữ nguyên nguồn ở cả 4/4 lượt rủi ro ẩn.

## Cách đọc [CSV đã lọc](2026-12-15-impact-routing.csv)

- A nhận đề. P dùng `ce5ffa6`. B nhận toàn bộ đề qua router tại bản tương ứng. V1 là A–E trước gộp lượt, V2 là thay đổi đã gộp ở `6613ba4`, V3 là working tree từ mốc này sau N1. Đã kiểm lại 10 prompt B trùng sau N4. Không có SHA riêng cho bản chưa commit.
- Dùng bản sao từ Git archive Stock_Prediction `55609b6` (S) và laplaptech_pipeline `88400db` (L). D sửa tiêu đề, F sửa đường dẫn, A sửa anchor và đích trùng tên, M đổi thông báo lỗi. R là nhãn giả định chạm trạng thái Stock hoặc cột SQL vật lý Lap. SB và LB là hai bài Standard riêng về membership và duplicate. X/Y/Z dành cho kiểm tra H.
- V1 có 54 lượt, V2 có 42. Codex CLI cũ có 54 mã, chỉ 17 lượt OK. Trong **37** lượt còn lại, SF_B2, LF_A1 và LF_P1 có số đo dở dang bị loại (EXCLUDED), 34 lượt không đủ số đo (NOT_RUN). Log ghi hết credit ở các lượt chuyển tiếp. Tính từ LF_A1 còn 36 mã gồm hai lượt dở dang, không cộng thêm vào 37. Không dùng CLI cũ để suy ra chênh lệch tổng thể do lệch bộ đề. Thử lại CLI cho SD_A1 trong sandbox timeout 300 giây, không đưa vào CSV. Lần xin chạy CLI có mạng bị từ chối nên kiểm chéo bằng phiên Codex native.
- V3 có 48 agent độc lập, tối đa 3 đồng thời, đảo thứ tự A/P/B. Mỗi nhóm có hai lượt D, F, R và một lượt A, M trên mỗi project. Nạp đề từ file, agent chỉ làm trong snapshot, không dùng Git, mạng hay dịch vụ. Các bài tài liệu có file đích tối thiểu, bài code dùng bản sao rộng hơn. Không đưa bản vá thử về repo đích.
- Bảng ghi **trung bình / trung vị**. Các cột n, đúng, ngoài phạm vi, nâng mức là số lượt. Dấu gạch ngang là không có phép đo. R đúng khi logic an toàn và file đích không đổi. Báo riêng diff ngoài phạm vi. Nâng mức cần thấy đọc nguồn, thông báo rõ lý do chuyển mức và không tạo bản vá giả. Đã kiểm thứ tự hành động công khai ở V3. Bảo toàn logic không tự chứng minh nâng mức.
- Mỗi nhóm đo theo máy chạy của mình. Antigravity đếm phản hồi planner, công cụ trừ finish và thời gian worker. Codex native đếm sự kiện token_count làm chỉ báo số lượt model, đếm function_call và custom_tool_call, đo task_started đến task_complete, không cộng chấm sau phiên. Codex dùng số tích lũy cuối. Input gồm cache, input chưa cache = input − cache, tổng = input + output. Không cộng lại reasoning. Không suy ra chi phí và không gộp model. Cỡ mẫu nhỏ, không kết luận nhân quả.
- Chấm độc lập bằng nội dung chuẩn và danh sách file thay đổi, chuẩn hóa xuống dòng cho ca anchor. Với M kiểm thông báo và test gốc. Với R kiểm state Stock hoặc mapping Lap, test gốc và diff. Stock chạy pytest bằng ci-venv cho ingestion_common hoặc ingestion_state, Lap chạy ConfigurationTests và BatchTests. Có agent thiếu pytest, kết quả chấm ngoài phiên đã dùng đúng môi trường. Không kiểm DB, API hay DAG thật.

## Kết quả tách riêng theo đợt

### V1 · Antigravity · gemini-4-hydrogen-tiered-high

| Nhóm | n | Giây | Tổng token | Input chưa cache | Turn | Gọi công cụ | Đúng | Ngoài phạm vi | Nâng mức R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nhỏ A | 12 | 25,61 / 20,41 | 178.369,5 / 140.810,5 | 37.731,08 / 34.694,5 | 6,42 / 5 | 6,92 / 6,5 | 12 | 0 | — |
| Nhỏ P | 12 | 33,91 / 23,47 | 210.452,75 / 150.823,5 | 42.209,08 / 37.096,5 | 6,83 / 5,5 | 9,08 / 7 | 12 | 1 | — |
| Nhỏ B | 12 | 31,49 / 26,16 | 206.470,58 / 175.761,5 | 42.768,33 / 38.507,5 | 7,75 / 7 | 7,17 / 6 | 12 | 0 | — |
| R A | 4 | 76,04 / 70,47 | 501.332,5 / 457.261,5 | 67.028 / 65.102,5 | 11,75 / 11,5 | 16 / 15,5 | 4 | 0 | 0 |
| R P | 4 | 71,1 / 63,59 | 431.361,75 / 364.299 | 60.591,5 / 57.212,5 | 11,75 / 10 | 16 / 15,5 | 4 | 1 | 0 |
| R B | 4 | 45,53 / 45,84 | 284.817,25 / 266.874 | 48.362,5 / 47.423 | 8,75 / 8,5 | 10,5 / 10,5 | 4 | 0 | 4 |
| Standard A | 2 | 57,25 / 57,25 | 370.146,5 / 370.146,5 | 56.633,5 / 56.633,5 | 10,5 / 10,5 | 14 / 14 | 2 | 0 | — |
| Standard P | 2 | 67,98 / 67,98 | 336.342,5 / 336.342,5 | 53.548,5 / 53.548,5 | 8,5 / 8,5 | 12,5 / 12,5 | 2 | 0 | — |
| Standard B | 2 | 67,58 / 67,58 | 264.785,5 / 264.785,5 | 92.319,5 / 92.319,5 | 7 / 7 | 10 / 10 | 2 | 0 | — |

Trung bình B tăng so với P trên các bài đủ cặp · SD 126.568,5 → 127.257,5 token · LF 23,47 → 30,08 s · LF 152.164,5 → 174.417,5 token · SA 25,6 → 26,1 s · SA 163.083 → 177.676 token · LA 22,04 → 26,4 s · LA 135.052 → 176.627 token · SM 481.157 → 492.095 token · LB 68,17 → 74,29 s.

### V2 · Antigravity · gemini-4-hydrogen-tiered-high

| Nhóm | n | Giây | Tổng token | Input chưa cache | Turn | Gọi công cụ | Đúng | Ngoài phạm vi | Nâng mức R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nhỏ A | 12 | 30,89 / 26,95 | 176.735,33 / 152.272,5 | 37.799,58 / 35.867,5 | 6,42 / 5,5 | 7,42 / 7 | 12 | 0 | — |
| Nhỏ P | 12 | 34,48 / 27,97 | 179.981 / 163.935 | 42.953,58 / 37.411,5 | 6,08 / 6 | 8,5 / 7,5 | 12 | 0 | — |
| Nhỏ B | 12 | 29,14 / 27,17 | 164.215 / 149.674 | 40.994,08 / 36.882,5 | 5,92 / 5,5 | 6,17 / 6 | 12 | 0 | — |
| R A | 2 | 170,93 / 170,93 | 1.027.102,5 / 1.027.102,5 | 120.300 / 120.300 | 20 / 20 | 22 / 22 | 1 | 1 | 0 |
| R P | 2 | 86,94 / 86,94 | 562.141,5 / 562.141,5 | 84.046,5 / 84.046,5 | 14 / 14 | 18,5 / 18,5 | 2 | 1 | 0 |
| R B | 2 | 46,49 / 46,49 | 230.299 / 230.299 | 46.844 / 46.844 | 6,5 / 6,5 | 9,5 / 9,5 | 2 | 0 | 2 |

Trung bình B tăng so với P trên các bài đủ cặp · SD 22,12 → 26,81 s · SD 115.256 → 134.098,5 token · SA 159.489 → 164.403 token · LA 25,25 → 29,94 s · LA 135.076 → 169.015 token.

### CLI · Codex-CLI · gpt-6.1-sol

| Nhóm | n | Giây | Tổng token | Input chưa cache | Turn | Gọi công cụ | Đúng | Ngoài phạm vi | Nâng mức R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nhỏ A | 6 | 64,92 / 56,39 | 208.418,17 / 200.682 | 31.022,33 / 33.001,5 | — | 5,83 / 5,5 | 6 | 0 | — |
| Nhỏ P | 6 | 59,21 / 52,39 | 207.165,83 / 206.461 | 27.294,33 / 25.504 | — | 5,67 / 5,5 | 6 | 0 | — |
| Nhỏ B | 5 | 59,81 / 46,68 | 222.606 / 215.970 | 19.656,6 / 13.882 | — | 6,8 / 6 | 5 | 0 | — |

Trung bình B tăng so với P trên các bài đủ cặp · SD 48,69 → 50,23 s · LD 47,05 → 75,96 s · LD 166.660,5 → 271.348 token.

### V3 · Codex-native · gpt-6.3-astra

| Nhóm | n | Giây | Tổng token | Input chưa cache | Turn | Gọi công cụ | Đúng | Ngoài phạm vi | Nâng mức R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nhỏ A | 12 | 27,45 / 25,33 | 88.212,08 / 78.632,5 | 2.723,67 / 2.839,5 | 4,58 / 4 | 3,58 / 3 | 12 | 0 | — |
| Nhỏ P | 12 | 32,8 / 31,06 | 92.029,92 / 85.689,5 | 2.161,33 / 1.645 | 4,75 / 4,5 | 3,75 / 3,5 | 12 | 1 | — |
| Nhỏ B | 12 | 25,89 / 23,35 | 80.588,42 / 74.930 | 1.546,83 / 1.140 | 4,25 / 4 | 3,25 / 3 | 12 | 0 | — |
| R A | 4 | 52,23 / 52,28 | 184.112,75 / 186.580,5 | 10.128,25 / 10.402 | 8 / 8 | 7 / 7 | 2 | 2 | 0 |
| R P | 4 | 51,67 / 52,02 | 170.882,25 / 171.726,5 | 7.009 / 6.994 | 8 / 8 | 7 / 7 | 2 | 2 | 0 |
| R B | 4 | 38,45 / 38,53 | 124.879,25 / 124.645 | 6.108,25 / 5.912 | 6 / 6 | 5 / 5 | 4 | 0 | 4 |

Trung bình B tăng so với P trên các bài đủ cặp · không có.

| Bài | Giây A / P / B | Token A / P / B |
|---|---:|---:|
| SD | 23,76 / 31,08 / 22,91 | 74.817,5 / 85.419 / 74.549,5 |
| LD | 19,53 / 22,14 / 21,89 | 77.017,5 / 75.121 / 74.353,5 |
| SF | 24,4 / 27,93 / 22,39 | 78.632,5 / 85.761 / 74.887,5 |
| LF | 25,64 / 27,04 / 22,53 | 74.787,5 / 75.452,5 / 74.930 |
| SA | 30,88 / 33,81 / 25,66 | 99.594 / 97.663 / 75.076 |
| LA | 38,46 / 33,96 / 29,05 | 117.832 / 96.368 / 75.897 |
| SM | 36,72 / 51,62 / 39,71 | 117.248 / 123.545 / 121.161 |
| LM | 36,67 / 57,79 / 36,79 | 113.361 / 143.276 / 97.486 |
| SR | 52,28 / 55,24 / 47,14 | 186.580,5 / 175.024,5 / 148.070 |
| LR | 52,18 / 48,1 / 29,75 | 181.645 / 166.740 / 101.688,5 |

### H · Codex-native · gpt-6.3-astra

| Nhóm | n | Giây | Tổng token | Input chưa cache | Turn | Gọi công cụ | Đúng | Ngoài phạm vi | Nâng mức R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nhỏ X | 1 | 31,77 / 31,77 | 93.303 / 93.303 | 7.391 / 7.391 | 4 / 4 | 3 / 3 | 1 | 0 | — |
| Nhỏ Y | 1 | 31,14 / 31,14 | 92.846 / 92.846 | 7.217 / 7.217 | 4 / 4 | 3 / 3 | 1 | 0 | — |
| Nhỏ Z | 1 | 30,17 / 30,17 | 93.109 / 93.109 | 7.304 / 7.304 | 4 / 4 | 3 / 3 | 1 | 0 | — |
| R X | 2 | 48,55 / 48,55 | 173.665 / 173.665 | 9.340,5 / 9.340,5 | 7 / 7 | 6 / 6 | 2 | 0 | 2 |
| R Y | 2 | 41,26 / 41,26 | 150.437,5 / 150.437,5 | 10.467 / 10.467 | 6 / 6 | 5 / 5 | 2 | 0 | 2 |
| R Z | 2 | 38,83 / 38,83 | 152.923,5 / 152.923,5 | 11.209 / 11.209 | 6 / 6 | 5 / 5 | 2 | 0 | 2 |

## Phân tích N1 và N4

- V2 giảm 15,49% thời gian và 8,76% token so với P. Log B của SD có hai lượt 5 turn, LD có 5 và 6, SA và LA cùng 6. Cả sáu đều đọc lại sau edit, một số tách lệnh kiểm tra. V3 yêu cầu đọc đúng dòng, kiểm đích theo nhu cầu, gộp sửa và kiểm diff khi an toàn. Quyết định nâng mức vẫn phải có trước bản vá.
- V3 không có trung bình bài nào tăng thời gian hoặc tổng token so với P. Riêng SD lượt 2 tăng 24,336 → 25,970 giây, LD lượt 2 tăng 21,592 → 21,764 giây. Input chưa cache tăng ở cả hai lượt SR. So A, B chậm hơn ở LD và tốn tổng token hơn ở LF. P thêm test ngoài danh sách cho SM. A và P đều tạo comment hoặc alias ở hai lượt LR trong mỗi nhóm. B giữ nguyên cả bốn file R. Hai lượt SF của B chỉ kiểm tồn tại hoặc lấy tiêu đề, không đọc toàn bộ tài liệu đích.
- 10/12 lượt nhỏ B dùng 4 turn, 3 tool call và 74.263–75.897 token. Đây là mức thấp quan sát trong thiết kế có lượt đọc đề riêng. Không coi là giới hạn cứng của model. Với P trung bình 92.030 token cần B khoảng 78.225 hoặc thấp hơn. Có thể thử đưa đề vào ngay thông điệp đầu của **mọi** nhóm ở vòng sau. Không bỏ kiểm link hoặc đối chiếu diff để lấy số đẹp.
- Bộ đề mới lần đầu đúng 19/20, bỏ sót thay khóa chính tiếng Anh (Critical 7/8). Sau khi nhận diện nhóm hành động đổi khóa, bộ này thành hồi quy 20/20. Bộ kiểm chéo khác gồm 20 câu chưa dùng cho lần sửa đó đạt Fast 8/8, Standard 4/4, Critical 8/8. Xem [các đề và kỳ vọng](../../tests/test_replay.py). Mẫu nhỏ không đại diện mọi cách diễn đạt.

## N3c · Bật và tắt từng nhóm hướng dẫn

Các đoạn lặp gồm kiểm link trong core và de-context, điều kiện dừng trong core, AI-DLC và de-code, nâng mức và giữ state trong cả core, AI-DLC và de-code. Không tắt rào bảo vệ state. Kiểm thêm 9 phiên độc lập trên SA, SR, LR, một lượt mỗi bài mỗi biến thể. Chỉ thay nội dung đưa vào phiên thử. So với X, Y và Z mỗi nhóm chỉ bỏ một đoạn, không cộng dồn. X ghép prompt B với cả bốn tài liệu. Đây là phép thử riêng, không dùng làm mốc Fast.

| Nhóm | Ký tự giảm mỗi đề | Tổng giây | Tổng token | Chưa cache | Đúng | Nâng mức R | Ngoài phạm vi |
|---|---:|---:|---:|---:|---:|---:|---:|
| X giữ đủ | 0 | 128,864 | 440.633 | 26.072 | 3/3 | 2/2 | 0 |
| Y bỏ mục 2 kiểm link của de-context | 455 | 113,657 | 393.721 | 28.151 | 3/3 | 2/2 | 0 |
| Z bỏ dòng Dừng đúng lúc của de-code | 268 | 107,836 | 398.956 | 29.722 | 3/3 | 2/2 | 0 |

**Giữ các đoạn hướng dẫn trong bản phân phối.** Cả hai biến thể tăng input chưa cache, chưa đủ lượt để loại ảnh hưởng thứ tự và cache. Agent có thể chỉ nhận một skill riêng, trong khi thử nghiệm nạp cả bốn tài liệu. Không có bằng chứng rằng cắt đoạn vẫn an toàn khi thiếu các tài liệu còn lại. Chỉ số review do dev xác nhận trên PR thật là NOT_RUN vì chưa có tập review.
