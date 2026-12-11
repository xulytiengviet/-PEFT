# CVNSS4.0-PEFT v1.0.0-rc.1
Gold Data & Reproducible Fine-Tuning Framework | Long Ngo | CVNSS4.0

Trạng thái: reference implementation, chưa chứng nhận production. Không kèm dữ liệu Gold thực tế hoặc trọng số Teacher/Student. Không xem dữ liệu do LLM sinh là Gold trước khi được duyệt.

## Đề xuất nghiên cứu và quy trình chuẩn hóa
- [Trang nghiên cứu v1.0 (HTML)](index.html) — đề cương khoa học, IR CVNSS4.0, SOP-PEFT-09, thiết kế đối chứng, KPI và checklist bằng chứng.
- [NLP2026 — Bài tổng thuật và registry](https://github.com/xulytiengviet/NLP2026) · [CVNSS4.0 — Linguistic IR](https://github.com/xulytiengviet/CVNSS4.0).
- GitHub Pages: Settings → Pages → Deploy from a branch → main / (root). Trang là đề xuất nghiên cứu, không báo cáo kết quả huấn luyện chưa đo.

## Quick start (Linux reference; Windows dùng WSL2)
1. Đọc docs/SOP.md và docs/KPI.md. Chọn tác vụ QA hẹp, khóa test trước.
2. Node 22.16.0, Python 3.11.11 (profile đề xuất). Converter vendored giữ nguyên byte. Chạy:
```sh
node --test tests/gold.test.cjs
node src/gold.cjs reviewed.jsonl gold
node src/gold.cjs reviewed.jsonl gold-repeat
python src/verify.py gold gold-repeat
```
Input: xem docs/DATA.md. Dữ liệu chỉ qua cổng khi toàn bộ record hợp lệ; không tự sửa nhãn.
3. Cài môi trường theo requirements.in (chỉ pin trực tiếp, chưa phải lock đầy đủ). Tạo wheelhouse/lock có hash, image digest và snapshot model/tokenizer tại revision SHA bất biến. Tạo manifest:
```sh
python src/verify.py snapshot /path/to/base model-lock.json
```
4. Huấn luyện offline, cùng môi trường và cùng snapshot:
```sh
export PYTHONHASHSEED=20261211 CUBLAS_WORKSPACE_CONFIG=:4096:8 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python src/train.py /path/to/base model-lock.json gold run-a lora cpu
python src/train.py /path/to/base model-lock.json gold run-b lora cpu
python src/verify.py run-a run-b
```
Chạy mode base và full để đối chứng; GPU: cuda; các mode dora, qlora, qdora là profile thử nghiệm, không bảo đảm deterministic. CPU FP32 phù hợp mô hình nhỏ; không mặc định 3B chạy nhanh trên CPU.
5. Đọc metrics.json; đối chiếu audit độc lập theo docs/KPI.md. Chưa đủ bằng chứng = NOT CERTIFIED. Không dùng holdout để tuning.
## Tham chiếu
- [PEFT LoRA](https://huggingface.co/docs/peft/en/package_reference/lora)
- [PEFT quantization](https://huggingface.co/docs/peft/en/developer_guides/quantization)
- [PyTorch reproducibility](https://docs.pytorch.org/docs/stable/notes/randomness.html)
- [Vcorplus](https://github.com/xulytiengviet/Vcorplus)
- [CVNSS4.0](https://github.com/xulytiengviet/CVNSS4.0)
Converter: giữ nguyên bản tác giả cung cấp; không tái cấp phép thay chủ sở hữu.
