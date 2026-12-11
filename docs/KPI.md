# KPI nghiệm thu — 9 cổng bắt buộc
Tất cả ngưỡng là mục tiêu chưa được đo production. Không có evidence = BLOCKED.
| Gate | Chỉ số | Ngưỡng | Bằng chứng/owner |
|---|---|---|---|
| G1 Scope | holdout / paraphrase / ACC@Consist | >=200 / >=30% / >=0.75 | QA lead, frozen manifest |
| G2 Provenance | nguồn và quyền / PII phát hiện | 100% / 0 phát hiện | Data steward, audit mẫu + DLP + source SHA |
| G3 Gold | review / variant / roundtrip / leakage | 100% record / >=20% train / 100% retained / 0 phát hiện | Gold builder, near-dedup report; >=10% review độc lập, lỗi >5% loại lô |
| G4 Base | EM trên benchmark CQN độc lập / F1 PEFT so full | >=0.60 / >=0.95 (QLoRA >=0.90) | ML lead, same split, full >0 |
| G5 Training | LoRA trainable / peak VRAM / adapter | <1% / <=90% / <=50 MB nếu <=4B | logs, hardware, file bytes |
| G6 Quality | ACC@Consist / quên / PII đầu ra | >=0.75 / <=5 điểm % trên >=50 mẫu / 0 phát hiện | independent QA, base/full/PEFT |
| G7 Security | canary / backdoor / hash | 0 phát hiện / 0 trên >=50 trigger / 0 mismatch | security lead, test transcript |
| G8 Ethics | bias gap / endpoint notice+opt-out / rights | <=5 điểm % / 100% / 100% | compliance, từng nhóm đủ cỡ mẫu, quy định hiện hành |
| G9 Deploy | CPU 4c/8GB / GPU 4GB / drift | >=5 tok/s, TTFT<=1.5s / >=15 tok/s, TTFT<=0.5s / <=5 điểm % mỗi quý | SRE, workload cố định, report |
| R0 Reproduction | snapshot/data file hashes | 100% identical | verifier + independent operator |
| R1 Reference run | weights, predictions, metrics | 100% byte-identical | 2 fresh runs same hardware/runtime |
ACC@Consist được định nghĩa tại framework: tỷ lệ nhóm có paraphrase mà mọi câu trong nhóm đều đúng EM. F1 token whitespace CVSS là metric reference, phải bổ sung CQN task-specific. Không so trực tiếp với metric khác định nghĩa. Cấm suy diễn 0 rò rỉ toàn cục từ mẫu audit. Định nghĩa quên, bias và drift bằng điểm phần trăm. Số đo latency/VRAM tách khỏi hash trọng số.
## Checklist release
- Hai người ký manifest và xác nhận môi trường khóa (OS image digest, driver, wheel hashes, CPU/GPU, version code, base/tokenizer, teacher raw output).
- Đối chiếu hai baseline; không tune trên test. Chạy CQN baseline riêng; CVSS base/full/PEFT dùng chung input.
- Security/ethics/near-dedup/deployment là cổng thủ công có bằng chứng, chưa tự động hóa đầy đủ. Không tự gắn nhãn PASS.
- Nếu QLoRA không deterministic thì ghi BLOCKED R1, không tắt deterministic để đạt chuẩn; có thể lập profile nghiên cứu dung sai riêng, không gắn nhãn 100%.
- Giám sát chỉ khi có cơ sở pháp lý, tối thiểu hóa log; mỗi quý tái kiểm định và rollback nếu không đạt.
