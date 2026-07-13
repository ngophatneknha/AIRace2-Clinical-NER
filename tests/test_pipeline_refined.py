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
        # Try to find exactly as provided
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
            # Try a case-insensitive lookup
            idx_lower = full_text.lower().find(text_to_find.lower(), current_idx)
            if idx_lower == -1:
                idx_lower = full_text.lower().find(text_to_find.lower(), 0)
            if idx_lower != -1:
                start = idx_lower
                end = idx_lower + len(text_to_find)
                # update the text to match original casing!
                c_copy = c.copy()
                c_copy['text'] = full_text[start:end]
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
1. TRIỆU_CHỨNG: Tên triệu chứng bệnh nhân mắc phải (ví dụ: ho, sốt, đau ngực, đánh trống ngực, mệt mỏi, khó thở, tức ngực, ý thức suy giảm, chảy máu nhiều, cơn co tử cung, thai máy tốt, ra huyết âm đạo, vỡ ối, rỉ ối...)
2. CHẨN_ĐOÁN: Tên bệnh lý hoặc chẩn đoán (ví dụ: xơ gan do rượu, hội chứng não gan, tăng huyết áp, trào ngược dạ dày, bệnh tim mạch do xơ vữa động mạch, phình động mạch chủ nhỏ, thai 41 tuần...)
3. THUỐC: Tên thuốc và liều lượng (ví dụ: metoprolol 25mg po bid, doxycycline, atenolol...)
4. TÊN_XÉT_NGHIỆM: Tên xét nghiệm, thăm dò cận lâm sàng (ví dụ: ecg, điện tâm đồ, chụp x-quang ngực, phân tích nước tiểu, siêu âm gan mật, wbc, alt, ast...)
5. KẾT_QUẢ_XÉT_NGHIỆM: Kết quả/giá trị tương ứng với xét nghiệm (ví dụ: 14,43, 76,4, tăng, bình thường, giãn đường mật, sỏi đoạn cuối ống mật chủ...)

Quy tắc quan trọng về 'text':
- Trường 'text' phải là một phân đoạn (substring) xuất hiện liên tục và khớp từng ký tự trong văn bản gốc. KHÔNG tự ý dịch, thêm bớt, sửa đổi ký tự (ví dụ: không đổi 'chưa' thành 'không', không tự sửa chính tả).
- Nếu khái niệm bị phủ định (ví dụ: "chưa ra huyết âm đạo"), hãy trích xuất phần thuật ngữ y khoa là "ra huyết âm đạo" (hoặc "ra huyết âm đạo (VB -)" tùy theo văn bản gốc) làm 'text', và thêm "isNegated" vào 'assertions'. KHÔNG bao gồm từ phủ định ("không", "chưa", "chưa có") trong trường 'text' của khái niệm.
- KHÔNG trích xuất các thủ thuật/can thiệp y tế (như: đặt shunt, nội soi, đặt stent, phẫu thuật, chuyển viện...) làm THUỐC hay TRIỆU_CHỨNG hay CHẨN_ĐOÁN.

Đối với assertions: chỉ giới hạn trong CHẨN_ĐOÁN, THUỐC và TRIỆU_CHỨNG. Gồm tối đa 3 nhãn:
  - "isNegated": Nếu khái niệm bị phủ định trong văn bản
  - "isFamily": Nếu liên quan đến tiền sử gia đình/người thân
  - "isHistorical": Nếu là tiền sử bệnh hoặc thuốc đã dùng trước đây của bệnh nhân (ví dụ: có tiền sử sử dụng rượu bia, thuốc trước khi nhập viện...)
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

print("--- 31.txt ---")
res31 = process_test_file(r"D:\AIRace2\input\31.txt")
print(json.dumps(res31, indent=2, ensure_ascii=False))

print("--- 1.txt ---")
res1 = process_test_file(r"D:\AIRace2\input\1.txt")
print(json.dumps(res1, indent=2, ensure_ascii=False))
