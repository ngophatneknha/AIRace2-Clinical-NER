import re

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

def advanced_split_concepts(concepts):
    split_results = []
    for c in concepts:
        text = c.get("text", "").strip()
        ctype = c.get("type", "").strip()
        assertions = c.get("assertions", [])
        
        # Check if it contains a test name followed by findings
        matched_test = None
        for t in TEST_NAMES:
            # We want to match the test name at the beginning or as a prefix
            # E.g. "siêu âm tim qua thành ngực: EF30, ..."
            pattern = re.compile(r'^(' + re.escape(t) + r')(?:\s*[:,\s\-là|cho thấy]+)(.*)$', re.IGNORECASE)
            match = pattern.match(text)
            if match:
                matched_test = match.group(1).strip()
                rest = match.group(2).strip()
                break
                
        if matched_test and rest:
            # We split the rest by commas, semicolons, and "và" to get individual findings
            # E.g. "EF30, mất vận động vùng đỉnh, hở van ba lá vừa-nặng (mod-severe TR) và hở van hai lá/van động mạch chủ nhẹ (mild ARMR)"
            # Let's replace " và " with comma to split uniformly
            rest_norm = re.sub(r'\s+và\s+', ', ', rest)
            # Split by comma or semicolon, but NOT inside parentheses (to keep "vừa-nặng (mod-severe TR)" intact)
            # We can use a regex that splits by comma/semicolon only if they are not followed by a closing parenthesis without an opening one.
            # A simpler way is to split by comma/semicolon, and then merge parts if they have unbalanced parentheses.
            parts = re.split(r'[,;]+', rest_norm)
            findings = []
            current = []
            for p in parts:
                p_str = p.strip()
                if not p_str:
                    continue
                current.append(p_str)
                # Check parentheses balance of the joined string
                joined = ", ".join(current)
                if joined.count('(') == joined.count(')'):
                    findings.append(joined)
                    current = []
            if current:
                findings.append(", ".join(current))
                
            # Add the test name
            split_results.append({
                "text": matched_test,
                "type": "TÊN_XÉT_NGHIỆM"
            })
            # Add each finding as KẾT_QUẢ_XÉT_NGHIỆM
            for f in findings:
                f_clean = f.strip().strip(".-:,").strip()
                if f_clean:
                    split_results.append({
                        "text": f_clean,
                        "type": "KẾT_QUẢ_XÉT_NGHIỆM"
                    })
        else:
            split_results.append(c)
            
    return split_results

# Test with the warning from file 20
test_concepts = [
    {
        "text": "siêu âm tim qua thành ngực: EF30, mất vận động vùng đỉnh, hở van ba lá vừa-nặng (mod-severe TR) và hở van hai lá/van động mạch chủ nhẹ (mild ARMR)",
        "type": "TÊN_XÉT_NGHIỆM"
    }
]

print("Original:")
print(test_concepts[0]["text"])
print("\nSplit results:")
for c in advanced_split_concepts(test_concepts):
    print(c)
