import requests
import json
import urllib.parse
import sys

sys.stdout.reconfigure(encoding='utf-8')

def query_ollama(prompt, model="qwen2.5:3b"):
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {
            "temperature": 0.0
        }
    }
    try:
        response = requests.post(url, json=payload, timeout=40)
        return response.json()['message']['content'].strip()
    except Exception as e:
        print(f"Ollama error: {e}")
        return ""

def locate_positions(full_text, concepts):
    results = []
    current_idx = 0
    for c in concepts:
        text_to_find = c['text']
        idx = full_text.find(text_to_find, current_idx)
        if idx == -1:
            idx = full_text.find(text_to_find, 0)
        
        if idx != -1:
            start = idx
            end = idx + len(text_to_find)
            c_copy = c.copy()
            c_copy['position'] = [start, end]
            results.append(c_copy)
            current_idx = end
        else:
            print(f"Warning: could not locate {repr(text_to_find)}")
            c_copy = c.copy()
            c_copy['position'] = [0, 0]
            results.append(c_copy)
    return results

def process_test_file(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()
    
    prompt = f"""Bạn là một chuyên gia AI Y tế. Hãy trích xuất tất cả các khái niệm y khoa từ văn bản dưới đây.
Văn bản:
\"\"\"{text}\"\"\"

Các loại khái niệm cần trích xuất:
1. TRIỆU_CHỨNG: Triệu chứng bệnh nhân mắc phải (ví dụ: ho, sốt, đau ngực, đánh trống ngực, buồn nôn, ngất xỉu, mệt mỏi, khó thở, tức ngực, ý thức suy giảm, chảy máu nhiều, cơn co tử cung, thai máy tốt, ra huyết âm đạo, vỡ ối, rỉ ối...)
2. CHẨN_ĐOÁN: Tên bệnh lý hoặc chẩn đoán lâm sàng của bác sĩ (ví dụ: xơ gan do rượu, hội chứng não gan, tăng huyết áp, trào ngược dạ dày, bệnh tim mạch do xơ vữa động mạch, phình động mạch chủ nhỏ, thai 41 tuần...)
3. THUỐC: Tên thuốc và liều lượng nếu có (ví dụ: metoprolol 25mg po bid, doxycycline, atenolol...)
4. TÊN_XÉT_NGHIỆM: Tên các xét nghiệm, thăm dò cận lâm sàng (ví dụ: ecg, điện tâm đồ, chụp x-quang ngực, phân tích nước tiểu, siêu âm gan mật, wbc, alt, ast...)
5. KẾT_QUẢ_XÉT_NGHIỆM: Các kết quả tương ứng với xét nghiệm (ví dụ: 14,43, 76,4, tăng, bình thường, giãn đường mật, sỏi đoạn cuối ống mật chủ...)

Lưu ý quan trọng:
- KHÔNG trích xuất các thủ thuật phẫu thuật hoặc can thiệp y tế (như: đặt shunt dẫn lưu, nội soi, đặt stent, đặt catheter, đặt đường truyền...) làm THUỐC hay TRIỆU_CHỨNG hay CHẨN_ĐOÁN.
- Trường 'text' phải khớp chính xác từng ký tự (bao gồm viết hoa, dấu) với văn bản gốc.
- Đối với assertions: chỉ giới hạn trong CHẨN_ĐOÁN, THUỐC và TRIỆU_CHỨNG. Gồm tối đa 3 nhãn:
  - "isNegated": Nếu khái niệm bị phủ định (ví dụ: không ho, chưa ra huyết âm đạo -> "ra huyết âm đạo" có assertion "isNegated"; chưa vỡ ối -> "vỡ ối" có assertion "isNegated"; chưa rỉ ối -> "rỉ ối" có assertion "isNegated")
  - "isFamily": Nếu liên quan đến tiền sử gia đình/người thân
  - "isHistorical": Nếu là tiền sử bệnh của chính bệnh nhân (ví dụ: có tiền sử sử dụng rượu bia, có tiền sử bệnh tim mạch...)
  Nếu không có, để rỗng [].

Hãy trả về kết quả dưới dạng một JSON Array duy nhất, chứa các object có định dạng:
[
  {{
    "text": "tên khái niệm",
    "type": "LOẠI_KHÁI_NIỆM",
    "assertions": ["thuộc_tính"]
  }}
]
Trả về CHỈ JSON Array, không giải thích gì thêm.
"""
    response = query_ollama(prompt)
    
    # Parse JSON
    try:
        if "[" in response:
            response = response[response.find("["):response.rfind("]")+1]
        concepts = json.loads(response)
    except Exception as e:
        print(f"JSON parsing error: {e}")
        print("Raw response:", response)
        concepts = []
        
    concepts = locate_positions(text, concepts)
    return concepts

res31 = process_test_file(r"D:\AIRace2\input\31.txt")
print(json.dumps(res31, indent=2, ensure_ascii=False))
