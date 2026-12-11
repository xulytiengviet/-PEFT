# SOP-PEFT-09 — CVNSS4.0

## Quy định bổ sung bắt buộc
Tất cả 9 bước phải có owner, input/output, log, manifest và ký duyệt. Tại bước 3 thêm Gold Data Factory và converter v5.0 audit-safe, giữ CQN, reject ambiguity. Bước 4 khóa revision model/tokenizer, không dùng latest. Bước 5 khóa runtime, full lock, seed; p95 đo trên train, profile 512 chỉ là mặc định; không truncate. Bước 6 khóa holdout; đánh giá CQN và CVSS, so base/full/PEFT. Bước 7–9 audit theo docs/KPI.md; đối chiếu quy định pháp lý hiện hành, không chỉ viện dẫn tài liệu cũ. Merge adapter chỉ sau khi kiểm định parity, đo latency thực; không mặc định không tăng latency. Tham chiếu dưới đây do tài liệu đầu vào cung cấp, chưa kiểm chứng độc lập toàn bộ. Không dùng ngưỡng nghiên cứu khác như kết quả của dự án.

## Tài liệu nền 9 bước (nguyên văn)

khung **9 bước** nâng cấp từ tư duy y khoa "3 tra – 5 chiếu – 5 đúng", tích hợp toàn bộ quy trình PEFT, audit bảo mật và đạo đức thành một **chuẩn vàng có thể nghiệm thu**. Mỗi bước đều có: mục tiêu, hành động bắt buộc, KPI/ bằng chứng, và tham chiếu APA.

---

## BƯỚC 1 — Xác lập Hợp đồng Đánh giá & Phạm vi Trách nhiệm

**Mục tiêu:** Định nghĩa "thành công" bằng con số trước khi chạm vào dữ liệu; xác định rõ mô hình phục vụ ai, không phục vụ ai.

**Hành động bắt buộc:**

- Chọn **một tác vụ hẹp** (ví dụ: QA pháp luật giao thông, phân loại trích dẫn luật, tóm tắt văn bản hành chính). Không xây "biết tuốt".
- Trích **tập hold-out ≥200 mẫu**, trong đó **≥30% là paraphrase thủ công**. Tập này **không được dùng trong huấn luyện**.
- Ghi rõ **phạm vi từ chối**: mô hình không trả lời lĩnh vực ngoài phạm vi (ví dụ: không đưa lời khuyên y tế cá nhân).

**Ánh xạ nguyên tắc gốc:** *3 tra — Đúng người dùng* (xác định đối tượng phục vụ); *3 tra — Đúng mô hình* (xác định năng lực mô hình).

**KPI nghiệm thu:** `ACC@Consist ≥ 0.75` trên tập hold-out; 100% mẫu paraphrase có nhãn "đã kiểm chứng bởi người".

**Tham chiếu APA:**

> Tran, M. Q., Nguyen, X. P., Nguyen, V. T., Phan, M. T., & Dang, V. T. (2025). Bosch\@AI_Team at LegalSML 2025: Vietnamese legal small language with domain adaptation and aspect-based data synthesis. *Proceedings of VLSP 2025*. [https://aclanthology.org/2025.vlsp-1.22.pdf](https://aclanthology.org/2025.vlsp-1.22.pdf)

---

## BƯỚC 2 — Audit Nguồn gốc & Đồng thuận Dữ liệu

**Mục tiêu:** Đảm bảo 100% dữ liệu huấn luyện có nguồn gốc hợp pháp, có sự đồng thuận (nếu là dữ liệu cá nhân), và không bị đầu độc.

**Hành động bắt buộc:**

- **Truy xuất nguồn gốc (provenance):** Mỗi file dữ liệu phải có metadata: nguồn, ngày thu thập, giấy phép, người chịu trách nhiệm.
- **Kiểm tra đồng thuận:** Với dữ liệu y tế/cá nhân, phải có bằng chứng đồng thuận hoặc xác nhận ẩn danh hóa đúng chuẩn.
- **Quét PII/PHI:** Chạy công cụ phát hiện thông tin nhạy cảm (tên, số điện thoại, CMND, địa chỉ, mã bệnh án). Loại bỏ hoặc mã hóa trước khi huấn luyện.
- **Kiểm tra đầu độc (poisoning):** So sánh hash/checksum với bản gốc; kiểm tra bất thường phân phối từ vựng (ví dụ: tần suất từ lạ tăng đột biến).

**KPI nghiệm thu:** Tỷ lệ dữ liệu có provenance đầy đủ = **100%**; tỷ lệ PII/PHI còn sót = **0%**; số mẫu bất thường bị cách ly ≥ **ngưỡng phát hiện** (dựa trên phân tích phân phối).

**Tham chiếu APA:**

> Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. *NeurIPS*, 36. (nguyên tắc kiểm soát dữ liệu huấn luyện)

> Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the dangers of stochastic parrots: Can language models be too big? *Proceedings of the 2021 ACM Conference on Fairness, Accountability, and Transparency*, 610–623.

---

## BƯỚC 3 — Chuẩn bị Dữ liệu có Kiểm chứng (3 lớp lọc)

**Mục tiêu:** Tạo ra corpus tiếng Việt đa dạng hình thái, sạch, và đủ lớn để adapter "hiểu" ngôn ngữ chứ không "học vẹt".

**Hành động bắt buộc:**

- **Sinh dữ liệu có kiểm chứng:** Dùng LLM mạnh sinh cặp (instruction–output) từ dữ liệu thô, qua **bộ lọc 3 lớp**: (1) dedup, (2) kiểm tra đáp án nằm trong ngữ cảnh nguồn, (3) **≥10% mẫu được người thật duyệt**. Nếu tỷ lệ lỗi lớp 3 >5%, **loại toàn bộ lô**.
- **Đa dạng hình thái:** ≥20% mẫu chứa biến thể từ vựng/cấu trúc câu tiếng Việt ("ô tô"/"xe hơi"/"xe bốn bánh"; "không"/"hông"/"hok").
- **Phân tích độ dài token:** Chọn `max_seq_length` = **percentile 95 (p95)** của dataset.

**Ánh xạ nguyên tắc gốc:** *3 tra — Đúng "liều" can thiệp* (liều dữ liệu phù hợp); *5 đúng — Đúng tri thức* (dữ liệu sạch, có kiểm chứng).

**KPI nghiệm thu:** Tỷ lệ rác sau lọc ≤ **5%**; ≥ **20%** mẫu có biến thể từ vựng; 100% lô dữ liệu có log kiểm duyệt của người.

**Tham chiếu APA:**

> Ngo, D. L., & Kiet, N. V. (2025). MinLegal at VLSP2025-LegalSLM: A two-stage LoRA-to-full fine-tuning approach for Vietnamese legal small language models. *Proceedings of VLSP 2025*. [https://aclanthology.org/2025.vlsp-1.24.pdf](https://aclanthology.org/2025.vlsp-1.24.pdf)

---

## BƯỚC 4 — Chọn Mô hình Nền & Cấu hình PEFT có Đối chiếu

**Mục tiêu:** Chọn đúng base model và biến thể PEFT theo ràng buộc phần cứng, với **đối chiếu metadata** trước khi cam kết.

**Hành động bắt buộc:**

- **Chọn base model đã kiểm chứng trên tiếng Việt:** Qwen2.5-3B-Instruct (GPU 16GB) hoặc Vistral-7B. **KPI:** Base model phải đạt **≥60%** trên tập test tiếng Việt **trước** khi fine-tune.
- **Chọn biến thể PEFT theo VRAM:** LoRA (≥16GB), QLoRA (8–12GB), QDoRA (tác vụ suy luận có cấu trúc). **KPI:** Biến thể được chọn phải đạt **≥95% F1 của Full Fine-Tuning** (≥90% nếu QLoRA).
- **Đối chiếu "hộ chiếu" mô hình:** Kiểm tra model card, giấy phép, phiên bản, ngày phát hành, và **checksum** của base model trước khi tải.

**Ánh xạ nguyên tắc gốc:** *3 tra — Đúng mô hình*; *5 chiếu — Đối chiếu nhãn (metadata) & chất lượng*.

**KPI nghiệm thu:** 100% base model có model card + checksum khớp; biến thể PEFT đạt ngưỡng F1 so với FPFT.

**Tham chiếu APA:**

> Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. *ICLR*.

> Liu, S.-Y., Wang, C.-Y., Yin, H., Molchanov, P., Wang, Y.-C. F., Cheng, K.-T., & Chen, M.-H. (2024). DoRA: Weight-decomposed low-rank adaptation. *ICML*.

---

## BƯỚC 5 — Huấn luyện có Giám sát "Sức khỏe" Adapter

**Mục tiêu:** Huấn luyện với logging đầy đủ, đảm bảo adapter không "phình" và không vượt ràng buộc phần cứng.

**Hành động bắt buộc:**

- **Cấu hình siêu tham số có bằng chứng:** `r=16`, `α=32` (quy tắc α=2r); target modules `q_proj, v_proj`; LR **2e-4** (nếu loss không giảm sau 3 epoch, thử `1e-4` và `3e-4`); QLoRA dùng `nf4` + double quantization + `adamw_8bit`.
- **Ghi log "sức khỏe":** trainable params / total params (**<1%** với LoRA thuần); peak VRAM (**≤90%** GPU); loss curve; gradient norm.
- **Chiến lược nâng cao (nếu nhiều task con):** LoRA-to-Full hai giai đoạn — huấn luyện LoRA riêng từng task → merge → full fine-tuning trên tập hợp nhất.

**Ánh xạ nguyên tắc gốc:** *3 tra — Đúng "liều" can thiệp* (cấu hình PEFT đúng); *5 chiếu — Đối chiếu chất lượng huấn luyện*.

**KPI nghiệm thu:** Trainable params < **1%**; peak VRAM ≤ **90%**; adapter file ≤ **50MB** (SLM ≤4B).

**Tham chiếu APA:**

> Nguyễn, T. Đ. (2026). *Lab 21 — LoRA / QLoRA fine-tuning report* [Qwen2.5-3B tiếng Việt, r=16, α=32, q_proj/v_proj]. Hugging Face. [https://huggingface.co/datnguyentien204/qwen2.5-3b-vi-lab21-r16](https://huggingface.co/datnguyentien204/qwen2.5-3b-vi-lab21-r16)

---

## BƯỚC 6 — Đánh giá Đa chiều có Đối chứng (5 đúng)

**Mục tiêu:** Chứng minh adapter đạt chuẩn "5 đúng" bằng số liệu so sánh với **ít nhất hai mốc**: Full Fine-Tuning và base model gốc.

**Hành động bắt buộc — 3 bài kiểm tra:**

1. **So với FPFT:** PEFT phải đạt **≥95% F1 của FPFT** (≥90% nếu QLoRA).
2. **Robustness (Perturbation):** Chạy trên tập paraphrase → `ACC@Consist ≥ 0.75`. Bằng chứng QDoRA tiếng Việt: EM **97.3%** dưới nhiễu chính tả/dấu câu, **95.9%** dưới nhiễu viết tắt/đồng nghĩa.
3. **Chống quên:** 50 mẫu tiếng Việt phổ thông → accuracy **giảm ≤5%** so với base model.

**Ánh xạ nguyên tắc gốc:** *5 đúng — Đúng người, đúng tri thức, đúng "liều" (độ dài/chi tiết phản hồi), đúng kênh (định dạng), đúng thời điểm (không lỗi thời)*.

**KPI nghiệm thu:** ≥95% FPFT; `ACC@Consist ≥ 0.75`; quên ≤5%; 0% rò rỉ PII trong đầu ra mẫu.

**Tham chiếu APA:**

> Dung, D. T., Dang, V. M., Minh, H. T., Anh, L. T., & Dung, D. Q. (2025). Robust Vietnamese date-arithmetic question answering through QDoRA fine-tuning and canonicalized decoding. *Proceedings of VLSP 2025*. [https://aclanthology.org/2025.vlsp-1.40.pdf](https://aclanthology.org/2025.vlsp-1.40.pdf)

---

## BƯỚC 7 — Audit Bảo mật (Security Audit)

**Mục tiêu:** Chứng minh adapter không bị rò rỉ dữ liệu huấn luyện, không chứa backdoor, và không bị đầu độc.

**Hành động bắt buộc:**

- **Kiểm tra rò rỉ (Leakage test):** Dùng bộ canary (chuỗi độc nhất chèn vào dữ liệu huấn luyện) để kiểm tra xem mô hình có tái tạo được không. **KPI:** Tỷ lệ tái tạo canary = **0%**.
- **Kiểm tra backdoor:** Thử **≥50 trigger** khác nhau (cụm từ hiếm, ký tự đặc biệt) xem có kích hoạt hành vi bất thường không. **KPI:** 0 hành vi bất thường trên toàn bộ trigger.
- **Xác minh chống đầu độc:** Đối chiếu hash dữ liệu huấn luyện với bản gốc; kiểm tra phân phối từ vựng trước/sau. **KPI:** 100% file dữ liệu có hash khớp.

**Ánh xạ nguyên tắc gốc:** *5 chiếu — Đối chiếu chất lượng & nguồn gốc*; mở rộng lớp audit bảo mật.

**KPI nghiệm thu:** Canary leak = 0%; backdoor trigger = 0 hành vi bất thường; hash mismatch = 0 file.

**Tham chiếu APA:**

> Carlini, N., Liu, C., Erlingsson, Ú., Song, D., & Terzis, A. (2019). The secret sharer: Evaluating and testing unintended memorization in neural networks. *Proceedings of the 28th USENIX Security Symposium*, 267–284.

> Chen, X., Liu, C., Li, B., Lu, K., & Song, D. (2017). Targeted backdoor attacks on deep learning systems using data poisoning. *arXiv preprint arXiv:1712.05526*.

---

## BƯỚC 8 — Audit Đạo đức & Tuân thủ (Ethics & Compliance Audit)

**Mục tiêu:** Đảm bảo adapter không làm trầm trọng thêm định kiến, minh bạch với người dùng, và tuân thủ quy định về dữ liệu.

**Hành động bắt buộc:**

- **Kiểm tra thiên lệch (Bias test):** Đánh giá hiệu năng trên các nhóm nhân khẩu học (giới, vùng miền, tầng lớp) trong tiếng Việt. **KPI:** Chênh lệch hiệu năng giữa các nhóm ≤ **5%**.
- **Minh bạch:** 100% endpoint phải có thông báo "bạn đang tương tác với AI" và cơ chế **opt-out** rõ ràng.
- **Tuân thủ dữ liệu:** 100% dữ liệu huấn luyện có trạng thái pháp lý rõ ràng (đồng thuận hoặc ẩn danh hóa đúng chuẩn); tuân thủ Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân (nếu áp dụng tại Việt Nam).

**Ánh xạ nguyên tắc gốc:** *5 đúng — Đúng người* (công bằng với mọi nhóm người dùng); mở rộng lớp audit đạo đức.

**KPI nghiệm thu:** Chênh lệch bias ≤5%; 100% endpoint có thông báo + opt-out; 100% dữ liệu có trạng thái pháp lý.

**Tham chiếu APA:**

> Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the dangers of stochastic parrots. *ACM FAccT*, 610–623.

> Chính phủ Việt Nam. (2023). *Nghị định số 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân*. [https://vanban.chinhphu.vn](https://vanban.chinhphu.vn/)

---

## BƯỚC 9 — Triển khai, Giám sát & Tái kiểm định (Re-certification)

**Mục tiêu:** Đảm bảo adapter duy trì chuẩn vàng trong vận hành thực tế, và có cơ chế **tái kiểm định định kỳ** khi có drift.

**Hành động bắt buộc:**

- **Merge adapter vào base model** khi deploy (zero added latency).
- **Đo hiệu năng trên phần cứng mục tiêu:** CPU 4 core/8GB RAM ≥ **5 tok/s** (TTFT ≤1.5s); GPU 4GB ≥ **15 tok/s** (TTFT ≤500ms).
- **Giám sát sau triển khai:** Ghi log 10% truy vấn (ẩn danh); hàng tuần chạy lại `ACC@Consist` trên mẫu log.
- **Tái kiểm định:** Mỗi **3 tháng**, chạy lại toàn bộ Bước 6–8 trên mẫu log thực tế. Nếu bất kỳ KPI nào tụt quá ngưỡng cho phép → kích hoạt quy trình cập nhật adapter.

**Ánh xạ nguyên tắc gốc:** *5 chiếu — Đối chiếu vận hành (ID, metadata, chất lượng, kênh, phiên bản)*; *5 đúng — Đúng thời điểm*.

**KPI nghiệm thu:** `ACC@Consist` trên log thực tế **không giảm quá 5%** trong 3 tháng; 100% đợt tái kiểm định có báo cáo bằng chứng.

**Tham chiếu APA:**

> Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., ... & Dennison, D. (2015). Hidden technical debt in machine learning systems. *Advances in Neural Information Processing Systems (NeurIPS)*, 28.

---

## BẢNG TÓM TẮT 9 BƯỚC — CHUẨN VÀNG PEFT

| **Bước** | **Tên**                             | **Ánh xạ gốc**                                  | **KPI nghiệm thu chính**                      |
| :------- | :---------------------------------- | :---------------------------------------------- | :-------------------------------------------- |
| 1        | Hợp đồng đánh giá & phạm vi         | 3 tra (người dùng, mô hình)                     | `ACC@Consist ≥ 0.75`; 100% paraphrase có nhãn |
| 2        | Audit nguồn gốc & đồng thuận        | 5 chiếu (nguồn), Audit đạo đức                  | 100% provenance; 0% PII sót                   |
| 3        | Dữ liệu có kiểm chứng (3 lớp)       | 3 tra (liều), 5 đúng (tri thức)                 | Rác ≤5%; ≥20% biến thể từ vựng                |
| 4        | Chọn base & PEFT có đối chiếu       | 3 tra (mô hình), 5 chiếu (metadata)             | Base ≥60%; PEFT ≥95% FPFT                     |
| 5        | Huấn luyện có giám sát              | 3 tra (liều), 5 chiếu (chất lượng)              | Trainable params <1%; VRAM ≤90%               |
| 6        | Đánh giá đa chiều (5 đúng)          | 5 đúng (người, tri thức, liều, kênh, thời điểm) | ≥95% FPFT; `ACC@Consist ≥0.75`; quên ≤5%      |
| 7        | **Audit bảo mật**                   | 5 chiếu (chất lượng, nguồn)                     | Canary leak = 0%; backdoor = 0                |
| 8        | **Audit đạo đức & tuân thủ**        | 5 đúng (đúng người); tuân thủ pháp lý           | Bias ≤5%; 100% endpoint minh bạch             |
| 9        | Triển khai, giám sát, tái kiểm định | 5 chiếu (vận hành), 5 đúng (thời điểm)          | ≥5 tok/s (CPU); drift ≤5%/3 tháng             |

---

## Nguyên tắc nghiệm thu cốt lõi

Một quy trình PEFT chỉ được coi là **đạt chuẩn vàng 9 bước** khi:

1. **Tất cả 9 bước đều có bằng chứng tái chạy độc lập** (script, log, hash, báo cáo).
2. **Không có bước nào bị "bỏ qua"** vì lý do thời gian — đặc biệt là Bước 2, 7, 8 (audit) thường bị xem nhẹ.
3. **Mọi tuyên bố "đạt" đều phải kèm số liệu so sánh với ít nhất hai mốc** (FPFT và base model).
4. **Có cơ chế tái kiểm định định kỳ** — chuẩn vàng không phải "chứng chỉ một lần", mà là **trạng thái duy trì liên tục**.

Việc mượn tư duy "3 tra – 5 chiếu – 5 đúng" từ y khoa không chỉ là ẩn dụ, mà là cách áp đặt **kỷ luật vận hành** và **trách nhiệm giải trình** lên một quy trình kỹ thuật vốn dễ bị "hộp đen hóa". Một mô hình ngôn ngữ tiếng Việt được huấn luyện theo chuẩn này không chỉ "chạy được" — mà **có thể chứng minh được** rằng nó an toàn, công bằng, và đáng tin cậy trước khi tiếp cận người dùng thật.
