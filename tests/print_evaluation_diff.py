import os
import json
import sys
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

# Import pipeline components
from process_all import process_file

# Sample ground truth from local_evaluate.py
GROUND_TRUTH = [
    {"text": "tăng huyết áp", "type": "CHẨN_ĐOÁN", "position": [12, 25], "assertions": ["isCurrent"], "candidates": ["I10"]},
    {"text": "đái tháo đường typ 2", "type": "CHẨN_ĐOÁN", "position": [30, 50], "assertions": ["isCurrent"], "candidates": ["E11"]},
    {"text": "rung nhĩ", "type": "CHẨN_ĐOÁN", "position": [72, 80], "assertions": ["isCurrent"], "candidates": ["I48.91", "I48.0", "I48.1", "I48.2", "I48.92"]},
    {"text": "suy thận mạn giai đoạn 3", "type": "CHẨN_ĐOÁN", "position": [82, 106], "assertions": ["isHistorical"], "candidates": ["N18.3"]},
    {"text": "bệnh tim thiếu máu cục bộ", "type": "CHẨN_ĐOÁN", "position": [125, 150], "assertions": ["isHistorical"], "candidates": ["I25.9"]},
    {"text": "đau ngực trái", "type": "TRIỆU_CHỨNG", "position": [190, 203], "assertions": ["isCurrent"]},
    {"text": "khó thở khi gắng sức", "type": "TRIỆU_CHỨNG", "position": [205, 225], "assertions": ["isCurrent"]},
    {"text": "amlodipine 10 mg po daily", "type": "THUỐC", "position": [300, 325], "assertions": ["isCurrent"], "candidates": ["308135"]},
    {"text": "aspirin 81 mg po daily", "type": "THUỐC", "position": [330, 352], "assertions": ["isCurrent"], "candidates": ["243670"]},
    {"text": "metoprolol succinate xl 50 mg po daily", "type": "THUỐC", "position": [360, 398], "assertions": ["isCurrent"], "candidates": ["866436"]},
    {"text": "atorvastatin 20 mg po daily", "type": "THUỐC", "position": [410, 437], "assertions": ["isCurrent"], "candidates": ["83367"]},
    {"text": "furosemide 40 mg po daily", "type": "THUỐC", "position": [450, 475], "assertions": ["isCurrent"], "candidates": ["309995"]},
    {"text": "kali clorua 600 mg po daily", "type": "THUỐC", "position": [480, 507], "assertions": ["isCurrent"], "candidates": ["1426462"]},
    {"text": "insulin glargine 10 units sc qhs", "type": "THUỐC", "position": [520, 552], "assertions": ["isCurrent"], "candidates": ["274786"]},
    {"text": "khó thở", "type": "TRIỆU_CHỨNG", "position": [600, 607], "assertions": ["isAbsent"]},
    {"text": "đau ngực", "type": "TRIỆU_CHỨNG", "position": [615, 623], "assertions": ["isAbsent"]},
    {"text": "ho", "type": "TRIỆU_CHỨNG", "position": [630, 632], "assertions": ["isAbsent"]}
]

# Write temporary file
temp_file = "temp_eval_diff.txt"
content = """Bệnh nhân nam, 65 tuổi, vào viện vì đau ngực trái và khó thở khi gắng sức.
Tiền sử: tăng huyết áp và đái tháo đường typ 2 kiểm soát kém. Phát hiện rung nhĩ cách đây 2 năm, suy thận mạn giai đoạn 3 và bệnh tim thiếu máu cục bộ.
Khám lâm sàng: không ghi nhận khó thở, đau ngực hay ho.
Thuốc đang sử dụng tại nhà: amlodipine 10 mg po daily, aspirin 81 mg po daily, metoprolol succinate xl 50 mg po daily, atorvastatin 20 mg po daily, furosemide 40 mg po daily, kali clorua 600 mg po daily, insulin glargine 10 units sc qhs.
"""

with open(temp_file, "w", encoding="utf-8") as f:
    f.write(content)

# Run process
predictions = process_file(temp_file)

if os.path.exists(temp_file):
    os.remove(temp_file)

# Detailed analysis
print("--- DETAILED DIFFERENCE ANALYSIS ---")
print("\n[GROUND TRUTH CONCEPTS]")
for i, g in enumerate(GROUND_TRUTH):
    print(f"{i}: Text: {repr(g['text'])}, Type: {g['type']}, Position: {g['position']}, Assertions: {g['assertions']}, Candidates: {g.get('candidates', [])}")

print("\n[PREDICTED CONCEPTS]")
for i, p in enumerate(predictions):
    print(f"{i}: Text: {repr(p['text'])}, Type: {p['type']}, Position: {p.get('position')}, Assertions: {p.get('assertions')}, Candidates: {p.get('candidates', [])}")

# Compare Texts/Positions
print("\n[TEXT & POSITION MATCHING]")
for g in GROUND_TRUTH:
    matched_preds = [p for p in predictions if p['type'] == g['type'] and p['text'].lower().strip() == g['text'].lower().strip()]
    if matched_preds:
        p = matched_preds[0]
        pos_diff = [g['position'][0] - p['position'][0], g['position'][1] - p['position'][1]] if g.get('position') and p.get('position') else None
        p_assertions = [("isAbsent" if a == "isNegated" else a) for a in (p.get('assertions') or [])]
        print(f"MATCHED: GT {repr(g['text'])} -> PRED {repr(p['text'])}, Position diff: {pos_diff}, Assertions: GT {g['assertions']} vs PRED {p_assertions}")
    else:
        print(f"MISSING PREDICTION: GT {repr(g['text'])} ({g['type']})")

for p in predictions:
    matched_gts = [g for g in GROUND_TRUTH if g['type'] == p['type'] and g['text'].lower().strip() == p['text'].lower().strip()]
    if not matched_gts:
        print(f"EXTRA PREDICTION (FP): PRED {repr(p['text'])} ({p['type']})")

# Compare Candidates
print("\n[CANDIDATE MATCHING]")
for g in GROUND_TRUTH:
    if g['type'] in ("CHẨN_ĐOÁN", "THUỐC"):
        matched_preds = [p for p in predictions if p['type'] == g['type'] and p['text'].lower().strip() == g['text'].lower().strip()]
        if matched_preds:
            p = matched_preds[0]
            intersection = set(g.get("candidates", [])) & set(p.get("candidates", []))
            print(f"GT: {repr(g['text'])}, Type: {g['type']}, GT Cands: {g.get('candidates')}, Pred Cands: {p.get('candidates')}, Intersection: {list(intersection)}")
