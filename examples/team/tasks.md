# US1 · Replay trong fixture cô lập

AC1 · Nạp lại một lô không tăng số khóa. AC2 · Lỗi trước publish không đẩy watermark.
T001 đã chốt hợp đồng. QA viết test từ hợp đồng độc lập, chỉ chạy tích hợp sau khi ghép.

- [x] T001 [US1] Chốt khóa và thời gian | owner=lead | ac=AC1,AC2 | writes=spec.md
- [ ] T002 [P] [US1] Sửa writer | owner=dev | ac=AC1,AC2 | writes=src/load.py,@db/state
- [ ] T003 [P] [US1] Viết fixture kỳ vọng tay | owner=qa | ac=AC1,AC2 | writes=tests/check.py
- [ ] T004 [US1] Rà diff và chạy fixture đã ghép | owner=review | ac=AC1,AC2 | writes=-
