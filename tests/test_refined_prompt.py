import requests
import json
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
        response = requests.post(url, json=payload, timeout=60)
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
            idx_lower = full_text.lower().find(text_to_find.lower(), current_idx)
            if idx_lower == -1:
                idx_lower = full_text.lower().find(text_to_find.lower(), 0)
            if idx_lower != -1:
                start = idx_lower
                end = idx_lower + len(text_to_find)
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

with open(r"D:\AIRace2\input\1.txt", "r", encoding="utf-8") as f:
    text_1 = f.read()

prompt = f"""Bạn là một hệ thống AI Y tế chuyên nghiệp có nhiệm vụ trích xuất và phân loại các khái niệm y khoa từ ghi chép lâm sàng tiếng Việt.

Hãy trích xuất tất cả các khái niệm thuộc các nhãn sau:
1. TRIỆU_CHỨNG: Triệu chứng, tình trạng khó chịu bệnh nhân gặp phải (ví dụ: ho, sốt, đau ngực, đánh trống ngực, mệt mỏi, khó thở, tức ngực, buồn nôn, nôn, đổ mồ hôi...)
2. CHẨN_ĐOÁN: Bệnh lý, chẩn đoán, tiền sử bệnh lý của bệnh nhân (ví dụ: xơ gan, tăng huyết áp, trào ngược dạ dày, bệnh tim mạch do xơ vữa động mạch, hen suyễn, viêm dạ dày, sỏi mật, nhồi máu cơ tim...)
3. THUỐC: Tên thuốc và liều lượng nếu có (ví dụ: metoprolol 25mg po bid, doxycycline, atenolol...)
4. TÊN_XÉT_NGHIỆM: Tên các xét nghiệm hoặc cận lâm sàng bệnh nhân thực hiện (ví dụ: ecg, điện tâm đồ, chụp x-quang ngực, phân tích nước tiểu, siêu âm gan mật, wbc, alt, ast, monitor holter...)
5. KẾT_QUẢ_XÉT_NGHIỆM: Các kết quả tương ứng với xét nghiệm (ví dụ: 14,43, 76,4, tăng, bình thường, nhịp xoang chiếm ưu thế, ngoại tâm thu nhĩ, không ghi nhận gì bất thường...)

Quy tắc quan trọng:
- Trường 'text' phải là một phân đoạn (substring) khớp chính xác từng ký tự trong văn bản gốc. KHÔNG tự ý dịch, thêm bớt hay sửa đổi từ ngữ trong 'text'.
- Đối với các khái niệm bị phủ định (ví dụ: "Không buồn nôn, hay nôn, đổ mồ hôi"), trích xuất phần thuật ngữ y khoa là "buồn nôn", "nôn", "đổ mồ hôi" làm 'text', và gán assertion "isNegated". KHÔNG bao gồm từ phủ định ("không", "chưa") trong 'text'.
- Đối với tiền sử bệnh hoặc thuốc dùng trước đây (nhập viện), gán assertion "isHistorical".
- KHÔNG trích xuất các thủ thuật phẫu thuật hoặc can thiệp y tế (như: đặt shunt, nội soi mật tụy, đặt stent, phẫu thuật, đặt catheter, đặt đường truyền, lấy sỏi...) làm THUỐC hay TRIỆU_CHỨNG hay CHẨN_ĐOÁN.
- Các thói quen sinh hoạt (uống cà phê, hút thuốc), tình trạng xã hội (như mất việc làm, căng thẳng công việc), hay các yếu tố lối sống KHÔNG phải là CHẨN_ĐOÁN hay TRIỆU_CHỨNG. Hãy bỏ qua chúng.
- TÊN_XÉT_NGHIỆM và KẾT_QUẢ_XÉT_NGHIỆM phải tách riêng biệt (ví dụ: "ecg bình thường" -> tách thành "ecg" là TÊN_XÉT_NGHIỆM và "bình thường" là KẾT_QUẢ_XÉT_NGHIỆM; "chụp x-quang ngực không ghi nhận gì bất thường" -> "chụp x-quang ngực" là TÊN_XÉT_NGHIỆM và "không ghi nhận gì bất thường" là KẾT_QUẢ_XÉT_NGHIỆM).

Ví dụ tham khảo:
---
Input:
1. Tiền sử bệnh
   Thuốc trước khi nhập viện
   - metoprolol 25mg po bid
   - doxycycline cho viêm tuyến mồ hôi
   Các bệnh lý mạn tính: nghi ngờ xơ gan do rượu
2. Tiền sử bệnh hiện tại
   Lý do nhập viện: đau bụng vùng thượng vị
   Triệu chứng hiện tại
   - Không buồn nôn, hay nôn, đổ mồ hôi
3. Đánh giá tại bệnh viện
   Kết quả xét nghiệm
   - ast (aspartate aminotransferase) là 319
   - alt (alanine aminotransferase) là 690

Output:
[
  {{"text": "metoprolol 25mg po bid", "type": "THUỐC", "assertions": ["isHistorical"]}},
  {{"text": "doxycycline", "type": "THUỐC", "assertions": ["isHistorical"]}},
  {{"text": "viêm tuyến mồ hôi", "type": "CHẨN_ĐOÁN", "assertions": ["isHistorical"]}},
  {{"text": "xơ gan do rượu", "type": "CHẨN_ĐOÁN", "assertions": ["isHistorical"]}},
  {{"text": "đau bụng vùng thượng vị", "type": "TRIỆU_CHỨNG", "assertions": []}},
  {{"text": "buồn nôn", "type": "TRIỆU_CHỨNG", "assertions": ["isNegated"]}},
  {{"text": "nôn", "type": "TRIỆU_CHỨNG", "assertions": ["isNegated"]}},
  {{"text": "đổ mồ hôi", "type": "TRIỆU_CHỨNG", "assertions": ["isNegated"]}},
  {{"text": "ast (aspartate aminotransferase)", "type": "TÊN_XÉT_NGHIỆM", "assertions": []}},
  {{"text": "319", "type": "KẾT_QUẢ_XÉT_NGHIỆM", "assertions": []}},
  {{"text": "alt (alanine aminotransferase)", "type": "TÊN_XÉT_NGHIỆM", "assertions": []}},
  {{"text": "690", "type": "KẾT_QUẢ_XÉT_NGHIỆM", "assertions": []}}
]
---

Hãy xử lý văn bản sau và trả về duy nhất một JSON Array kết quả, không kèm giải thích hay Markdown codeblock:

Văn bản cần trích xuất:
\"\"\"{text_1}\"\"\"
"""

response = query_ollama(prompt)
print("Response from Qwen:")
print(response)

try:
    if "[" in response:
        response = response[response.find("["):response.rfind("]")+1]
    concepts = json.loads(response)
    concepts = locate_positions(text_1, concepts)
    print("\n--- Located concepts ---")
    print(json.dumps(concepts, indent=2, ensure_ascii=False))
except Exception as e:
    print(f"Error parsing JSON: {e}")
