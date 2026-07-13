import re

# List of known symptoms that should definitely be TRIỆU_CHỨNG
SYMPTOM_PHRASES = [
    "đánh trống ngực", "khó thở", "mệt mỏi", "đau bụng", "đau thượng vị", 
    "đau ngực", "đau đầu", "đau hông", "buồn nôn", "nôn", "đổ mồ hôi", 
    "ớn lạnh", "ho", "táo bón", "lo âu", "mất ngủ", "tiểu đêm", "tiểu nhiều", 
    "tiểu khó", "ra huyết", "vỡ ối", "rỉ ối", "ngã", "thắt chặt ngực", 
    "giảm dung nạp gắng sức", "khó chịu vùng ngực"
]

# List of known test names
TEST_NAMES = [
    "chụp x-quang ngực", "x-quang ngực", "xquang ngực", "chụp x quang ngực",
    "phân tích nước tiểu", "tổng phân tích nước tiểu",
    "ecg", "điện tâm đồ", "electrocardiogram",
    "siêu âm tim qua thành ngực", "siêu âm tim", "siêu âm gan mật", "siêu âm",
    "monitor holter", "holter",
    "chụp ct ngực không thuốc cản quang", "chụp ct ngực", "chụp ct", "ct ngực",
    "xạ hình tưới máu cơ tim mibi", "xạ hình tưới máu cơ tim", "xạ hình tim bằng mibi", "xạ hình tim",
    "cấy máu"
]

# List of known results/findings
RESULT_PHRASES = [
    "không ghi nhận gì bất thường", "không ghi nhận bất thường", "chưa ghi nhận bất thường",
    "không có gì đáng chú ý", "không có gì bất thường", "bình thường", "không bất thường",
    "bình thường không có gì đáng chú ý", "không có bất thường"
]

def clean_and_split_concepts(concepts):
    cleaned = []
    for c in concepts:
        # 1. Sanitize keys (e.g., assert Assertions -> assertions)
        assertions = []
        for k, v in c.items():
            if k.lower().startswith("assert"):
                if isinstance(v, list):
                    assertions.extend(v)
        
        # Keep only valid assertion values
        valid_assertions = []
        for a in assertions:
            if a in ("isNegated", "isFamily", "isHistorical"):
                valid_assertions.append(a)
        if "assertions" in c and isinstance(c["assertions"], list):
            for a in c["assertions"]:
                if a in ("isNegated", "isFamily", "isHistorical") and a not in valid_assertions:
                    valid_assertions.append(a)
                    
        c_clean = {
            "text": c.get("text", "").strip(),
            "type": c.get("type", "").strip()
        }
        if c_clean["type"] in ("THUỐC", "CHẨN_ĐOÁN", "TRIỆU_CHỨNG"):
            c_clean["assertions"] = valid_assertions

        # 2. Fix type mismatches (Symptoms marked as CHẨN_ĐOÁN)
        text_lower = c_clean["text"].lower()
        if c_clean["type"] == "CHẨN_ĐOÁN":
            for sym in SYMPTOM_PHRASES:
                if sym in text_lower:
                    c_clean["type"] = "TRIỆU_CHỨNG"
                    break

        # 3. Handle combined Test + Result (e.g. "ecg bình thường")
        split_done = False
        if c_clean["type"] in ("TÊN_XÉT_NGHIỆM", "KẾT_QUẢ_XÉT_NGHIỆM", "CHẨN_ĐOÁN"):
            for test in TEST_NAMES:
                if test in text_lower:
                    for res in RESULT_PHRASES:
                        if res in text_lower:
                            # We found a combination! Split them.
                            # First find the exact matched test substring in original text
                            test_idx = text_lower.find(test)
                            res_idx = text_lower.find(res)
                            
                            # Extract original substrings keeping original case/spacing
                            test_orig = c_clean["text"][test_idx:test_idx+len(test)].strip()
                            res_orig = c_clean["text"][res_idx:res_idx+len(res)].strip()
                            
                            cleaned.append({
                                "text": test_orig,
                                "type": "TÊN_XÉT_NGHIỆM"
                            })
                            cleaned.append({
                                "text": res_orig,
                                "type": "KẾT_QUẢ_XÉT_NGHIỆM"
                            })
                            split_done = True
                            break
                if split_done:
                    break
        
        if not split_done:
            cleaned.append(c_clean)
            
    # Remove duplicates
    unique_cleaned = []
    seen = set()
    for c in cleaned:
        key = (c["text"].lower(), c["type"])
        if key not in seen and c["text"]:
            seen.add(key)
            unique_cleaned.append(c)
            
    return unique_cleaned

# Test list of concepts
test_concepts = [
  {
    "text": "đánh trống ngực",
    "type": "CHẨN_ĐOÁN",
    "assertions": []
  },
  {
    "text": "Khó thở nhẹ khó thở",
    "type": "CHẨN_ĐOÁN",
    "assert Assertions": [
      "isHistorical"
    ],
    "assertions": []
  },
  {
    "text": "chụp x-quang ngực không ghi nhận gì bất thường",
    "type": "TÊN_XÉT_NGHIỆM"
  },
  {
    "text": "ecg bình thường",
    "type": "TÊN_XÉT_NGHIỆM"
  }
]

print("Original:")
for c in test_concepts:
    print(c)
    
print("\nCleaned & Split:")
for c in clean_and_split_concepts(test_concepts):
    print(c)
