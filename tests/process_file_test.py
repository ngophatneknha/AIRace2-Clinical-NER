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
        response = requests.post(url, json=payload, timeout=40)
        return response.json()['message']['content'].strip()
    except Exception as e:
        return f"Error: {e}"

# Let's read 2.txt
with open(r"D:\AIRace2\input\2.txt", "r", encoding="utf-8") as f:
    text_2 = f.read()

prompt = f"""Bạn là một chuyên gia AI Y tế. Hãy trích xuất tất cả các khái niệm y khoa từ văn bản y tế dưới đây.
Văn bản:
\"\"\"{text_2}\"\"\"

Các loại khái niệm cần trích xuất:
1. TRIỆU_CHỨNG: Triệu chứng bệnh nhân mắc phải (ví dụ: ho, sốt, đau ngực, đánh trống ngực, buồn nôn, ý thức suy giảm...)
2. CHẨN_ĐOÁN: Tên bệnh lý hoặc chẩn đoán lâm sàng của bác sĩ (ví dụ: xơ gan do rượu, hội chứng não gan, tăng huyết áp, trào ngược dạ dày...)
3. THUỐC: Tên thuốc và liều lượng (ví dụ: metoprolol 25mg po bid, omeprazole...)
4. TÊN_XÉT_NGHIỆM: Tên các xét nghiệm hoặc cận lâm sàng bệnh nhân thực hiện (ví dụ: ecg, chụp x-quang ngực, phân tích nước tiểu...)
5. KẾT_QUẢ_XÉT_NGHIỆM: Các kết quả tương ứng với xét nghiệm (chỉ bao gồm giá trị số và đơn vị, ví dụ: 14,43, 76,4, tăng, bình thường...)

Lưu ý:
- Một thủ thuật hoặc can thiệp y tế (như "đặt shunt dẫn lưu tĩnh mạch cửa qua da") không thuộc 5 loại trên, hãy bỏ qua hoặc xem xét nếu có loại phù hợp (thường bỏ qua).
- Khái niệm cần giữ nguyên văn bản gốc trong trường "text".

Với mỗi khái niệm, hãy xác định các thuộc tính:
- text: Đoạn văn bản chính xác xuất hiện trong văn bản gốc.
- type: Một trong các nhãn [TRIỆU_CHỨNG, CHẨN_ĐOÁN, THUỐC, TÊN_XÉT_NGHIỆM, KẾT_QUẢ_XÉT_NGHIỆM].
- assertions: Các thuộc tính bổ nghĩa cho TRIỆU_CHỨNG, CHẨN_ĐOÁN, THUỐC. Có tối đa 3 giá trị:
  - "isNegated": Nếu khái niệm bị phủ định
  - "isFamily": Nếu khái niệm liên quan đến người nhà
  - "isHistorical": Nếu khái niệm liên quan đến tiền sử bệnh nhân (ví dụ: tiền sử sử dụng rượu bia)
  Nếu không có, để list rỗng [].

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
print("Response from Qwen:")
print(response)
