# Hệ thống Trích xuất Thực thể Lâm sàng tiếng Việt (Clinical NER)
Dự án tham dự cuộc thi AIRace 2026.

## 🚀 Tính năng nổi bật
1. **Pipeline Trích xuất Toàn diện**:
   - Trích xuất 5 loại thực thể y khoa: `CHẨN_ĐOÁN`, `THUỐC`, `TRIỆU_CHỨNG`, `TÊN_XÉT_NGHIỆM`, `KẾT_QUẢ_XÉT_NGHIỆM`.
   - Xác định chính xác ngữ cảnh lâm sàng (Assertions): `isNegated`, `isFamily`, `isHistorical`.
   - Ánh xạ các thực thể (Entity Mapping): chuẩn hóa bệnh sang ICD-10 và thuốc sang RxNorm qua cơ sở dữ liệu local SQLite.
2. **Kỹ thuật Huấn luyện và Cải tiến**:
   - Tự động sinh dữ liệu y khoa bổ sung (Synthetic Medical Notes) với `generate_synthetic_data.py` để gia tăng dữ liệu huấn luyện.
   - Huấn luyện thích ứng mô hình lớn (LoRA Fine-tuning) bằng QLoRA 4-bit giúp tối ưu hóa khả năng trích xuất thực thể chuyên sâu trên dữ liệu thực tế.
3. **Hiệu năng & Độ ổn định**:
   - Cơ chế song song đa luồng (Multi-threading) với khóa đồng bộ hóa Ollama (`ollama_lock`) tránh quá tải phần cứng.
   - Cơ chế Cache 3 lớp (Translations, Candidates, LLM Responses) giúp tối ưu hóa tốc độ suy luận và tiết kiệm tài nguyên.
   - Tự động chuẩn hóa văn bản đầu vào để đảm bảo tính nhất quán (CRLF/LF).

---

## 🛠️ Hướng dẫn Cài đặt & Chuẩn bị

### 1. Cài đặt Thư viện
Đảm bảo bạn đã cài đặt các thư viện cần thiết:
```bash
pip install -r requirements.txt
```
*Các thư viện chính bao gồm: `transformers`, `peft`, `trl`, `accelerate`, `bitsandbytes`, `datasets`, `requests`.*

### 2. Thiết lập cơ sở dữ liệu y tế local
Hệ thống sử dụng các cơ sở dữ liệu SQLite local để ánh xạ ICD-10 và RxNorm:
- Giải nén file `ICD10_Data-20260708T160754Z-3-001.zip` vào thư mục `ICD10_Data/`.
- Giải nén file `RxNorm_Data-20260708T160755Z-3-001.zip` vào thư mục `RxNorm_Data/`.

### 3. Cài đặt mô hình local (Ollama)
Cài đặt Ollama và tải về mô hình nền tảng:
```bash
ollama run qwen2.5:3b
```
*Lưu ý: Hệ thống được cấu hình mặc định chạy mô hình cục bộ `qwen2.5:3b` trên cổng mặc định `http://localhost:11434`.*

---

## 💻 Hướng dẫn Chạy Hệ thống

### 1. Sinh Dữ liệu bổ sung (Synthetic Data)
Để sinh thêm dữ liệu lâm sàng phục vụ huấn luyện:
```bash
python generate_synthetic_data.py
```
*Kết quả sẽ được lưu tại `data/synthetic_train.json`.*

### 2. Huấn luyện thích ứng LoRA (Fine-tuning)
Để chạy quá trình huấn luyện LoRA fine-tuning trên dữ liệu y tế:
```bash
python train_lora.py --model_name Qwen/Qwen2.5-3B-Instruct --epochs 3 --output_dir lora_weights
```
*Tham số LoRA weights sẽ được lưu tại thư mục `lora_weights/`.*

### 3. Chạy Pipeline trích xuất trên tập Test
Chạy trích xuất thực thể cho 100 file test đầu vào:
```bash
python process_all.py
```
*Các file kết quả JSON sẽ được xuất ra thư mục `output/`.*

### 4. Đánh giá cục bộ (Evaluation)
Để kiểm tra độ chính xác và tính tương thích của kết quả:
```bash
python local_evaluate.py
```

---

## 📁 Cấu trúc Thư mục Dự án
- `process_all.py`: Code xử lý chính của pipeline.
- `generate_synthetic_data.py`: Script sinh dữ liệu huấn luyện tự động.
- `train_lora.py`: Script huấn luyện LoRA cho mô hình y tế.
- `lora_weights/`: Thư mục chứa tham số weights đã được fine-tune.
- `medical_mappings.json` & `llm_cache.json`: Cache lưu trữ kết quả để tăng tốc xử lý.
- `ICD10_Data/` & `RxNorm_Data/`: Cơ sở dữ liệu mapping local SQLite.
- `input/`: Folder chứa 100 file văn bản lâm sàng đầu vào.
- `output/`: Folder chứa 100 file kết quả JSON sau khi trích xuất.
