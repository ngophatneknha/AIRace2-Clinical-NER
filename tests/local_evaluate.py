import os
import json
import re
import sys
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

# Import functions from process_all.py
from process_all import process_file

# Sample text from debai.txt
SAMPLE_TEXT = (
    "Danh sách thuốc trước nhập viện chính xác và đầy đủ. \r\n"
    "1. amlodipine 10 mg po daily\r\n"
    "2. aspirin 81 mg po daily\r\n"
    "3. metoprolol succinate xl 50 mg po daily\r\n"
    "4. guaifenesin ml po q6h:prn điều trị ho\r\n"
    "5. nystatin oral suspension 5 ml po qid:prn điều trị đau nhức\r\n"
    "6. acetaminophen 325-650 mg po q6h:prn điều trị sốt đau\r\n"
    "7. pravastatin 40 mg po daily\r\n"
    "8. docusate sodium 100 mg po bid điều trị táo bón\r\n"
    "9. senna 8.6 mg po bid:prn điều trị táo bón\r\n"
    "10. clonazepam 0.5 mg po qam:prn điều trị lo âu\r\n"
    "11. clonazepam 1.5 mg po qhs điều trị lo âu mất ngủ"
)

# Ground truth from debai.txt
GROUND_TRUTH = [
  {
    "text": "amlodipine 10 mg po daily",
    "type": "THUỐC",
    "candidates": ["308135"],
    "assertions": ["isHistorical"],
    "position": [58, 83]
  },
  {
    "text": "aspirin 81 mg po daily",
    "type": "THUỐC",
    "candidates": ["243670"],
    "assertions": ["isHistorical"],
    "position": [89, 111]
  },
  {
    "text": "metoprolol succinate xl 50 mg po daily",
    "type": "THUỐC",
    "candidates": ["866436"],
    "assertions": ["isHistorical"],
    "position": [117, 155]
  },
  {
    "text": "guaifenesin ml po q6h:prn",
    "type": "THUỐC",
    "candidates": ["392085"],
    "assertions": ["isHistorical"],
    "position": [161, 186]
  },
  {
    "text": "ho",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [196, 198]
  },
  {
    "text": "nystatin oral suspension 5 ml po qid:prn",
    "type": "THUỐC",
    "candidates": ["7597"],
    "assertions": ["isHistorical"],
    "position": [204, 244]
  },
  {
    "text": "đau nhức",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [254, 262]
  },
  {
    "text": "acetaminophen 325-650 mg po q6h:prn",
    "type": "THUỐC",
    "candidates": ["313782"],
    "assertions": ["isHistorical"],
    "position": [268, 303]
  },
  {
    "text": "sốt đau",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [313, 320]
  },
  {
    "text": "pravastatin 40 mg po daily",
    "type": "THUỐC",
    "candidates": ["904475"],
    "assertions": ["isHistorical"],
    "position": [326, 352]
  },
  {
    "text": "docusate sodium 100 mg po bid",
    "type": "THUỐC",
    "candidates": ["1099279"],
    "assertions": ["isHistorical"],
    "position": [358, 387]
  },
  {
    "text": "táo bón",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [397, 404]
  },
  {
    "text": "senna 8.6 mg po bid:prn",
    "type": "THUỐC",
    "candidates": ["312935"],
    "assertions": ["isHistorical"],
    "position": [410, 433]
  },
  {
    "text": "táo bón",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [443, 450]
  },
  {
    "text": "clonazepam 0.5 mg po qam:prn",
    "type": "THUỐC",
    "candidates": ["197527"],
    "assertions": ["isHistorical"],
    "position": [457, 485]
  },
  {
    "text": "lo âu",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [495, 500]
  },
  {
    "text": "clonazepam 1.5 mg po qhs",
    "type": "THUỐC",
    "candidates": ["197528"],
    "assertions": ["isHistorical"],
    "position": [507, 531]
  },
  {
    "text": "lo âu",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [541, 546]
  },
  {
    "text": "mất ngủ",
    "type": "TRIỆU_CHỨNG",
    "assertions": [],
    "position": [547, 554]
  }
]

# Write SAMPLE_TEXT to a temporary file
temp_file = "sample_test.txt"
with open(temp_file, "w", encoding="utf-8", newline="") as f:
    f.write(SAMPLE_TEXT)

# Clear candidate cache for sample drugs to force re-evaluation of the new priority matching logic
from process_all import candidate_cache, cache_lock
sample_drugs = [
    "amlodipine 10 mg po daily",
    "aspirin 81 mg po daily",
    "metoprolol succinate xl 50 mg po daily",
    "guaifenesin ml po q6h:prn",
    "nystatin oral suspension 5 ml po qid:prn",
    "acetaminophen 325-650 mg po q6h:prn",
    "pravastatin 40 mg po daily",
    "docusate sodium 100 mg po bid",
    "senna 8.6 mg po bid:prn",
    "clonazepam 0.5 mg po qam:prn",
    "clonazepam 1.5 mg po qhs"
]
with cache_lock:
    for d in sample_drugs:
        key = f"{d}||THUỐC"
        if key in candidate_cache:
            del candidate_cache[key]

print("Running pipeline on sample text...")
predictions = process_file(temp_file)

# Cleanup
if os.path.exists(temp_file):
    os.remove(temp_file)

print(f"\nExtracted {len(predictions)} concepts from sample text.")

# Compute WER
def levenshtein_distance(seq1, seq2):
    size_x = len(seq1) + 1
    size_y = len(seq2) + 1
    matrix = np.zeros ((size_x, size_y))
    for x in range(size_x):
        matrix [x, 0] = x
    for y in range(size_y):
        matrix [0, y] = y

    for x in range(1, size_x):
        for y in range(1, size_y):
            if seq1[x-1] == seq2[y-1]:
                matrix [x,y] = min(
                    matrix[x-1, y] + 1,
                    matrix[x-1, y-1],
                    matrix[x, y-1] + 1
                )
            else:
                matrix [x,y] = min(
                    matrix[x-1,y] + 1,
                    matrix[x-1,y-1] + 1,
                    matrix[x,y-1] + 1
                )
    return matrix[size_x - 1, size_y - 1]

# Text WER
gt_texts = " ".join([g.get("text", "") for g in GROUND_TRUTH]).split()
pred_texts = " ".join([p.get("text", "") for p in predictions]).split()
distance = levenshtein_distance(gt_texts, pred_texts)
wer = distance / len(gt_texts) if gt_texts else 0
text_score = max(0.0, 1.0 - wer)

# Jaccard Assertions (aligned by text & type to bypass position mismatch in the debai.txt description)
gt_assertions_set = set()
for g in GROUND_TRUTH:
    ctype = g.get("type", "")
    text_key = g.get("text", "").lower().strip()
    if ctype in ("CHẨN_ĐOÁN", "THUỐC", "TRIỆU_CHỨNG"):
        for a in g.get("assertions", []):
            gt_assertions_set.add((text_key, ctype, a))

pred_assertions_set = set()
for p in predictions:
    ctype = p.get("type", "")
    text_key = p.get("text", "").lower().strip()
    if ctype in ("CHẨN_ĐOÁN", "THUỐC", "TRIỆU_CHỨNG"):
        for a in p.get("assertions", []):
            a_mapped = "isAbsent" if a == "isNegated" else a
            pred_assertions_set.add((text_key, ctype, a_mapped))

if len(gt_assertions_set) == 0 and len(pred_assertions_set) == 0:
    jaccard_assertions = 1.0
elif len(gt_assertions_set) == 0 or len(pred_assertions_set) == 0:
    jaccard_assertions = 0.0
else:
    print(f"DEBUG: GT Assertions Set: {gt_assertions_set}")
    print(f"DEBUG: Pred Assertions Set: {pred_assertions_set}")
    print(f"DEBUG: Intersection: {gt_assertions_set & pred_assertions_set}")
    print(f"DEBUG: Union: {gt_assertions_set | pred_assertions_set}")
    intersection = len(gt_assertions_set & pred_assertions_set)
    union = len(gt_assertions_set | pred_assertions_set)
    jaccard_assertions = intersection / union

# Jaccard Candidates (aligned by text & type)
gt_candidates_set = set()
for g in GROUND_TRUTH:
    ctype = g.get("type", "")
    text_key = g.get("text", "").lower().strip()
    if ctype in ("CHẨN_ĐOÁN", "THUỐC"):
        for c in g.get("candidates", []):
            gt_candidates_set.add((text_key, ctype, c))

pred_candidates_set = set()
for p in predictions:
    ctype = p.get("type", "")
    text_key = p.get("text", "").lower().strip()
    if ctype in ("CHẨN_ĐOÁN", "THUỐC"):
        for c in p.get("candidates", []):
            pred_candidates_set.add((text_key, ctype, c))

if len(gt_candidates_set) == 0 and len(pred_candidates_set) == 0:
    jaccard_candidates = 1.0
elif len(gt_candidates_set) == 0 or len(pred_candidates_set) == 0:
    jaccard_candidates = 0.0
else:
    print(f"DEBUG: GT Candidates Set: {gt_candidates_set}")
    print(f"DEBUG: Pred Candidates Set: {pred_candidates_set}")
    print(f"DEBUG: Intersection Cands: {gt_candidates_set & pred_candidates_set}")
    print(f"DEBUG: Union Cands: {gt_candidates_set | pred_candidates_set}")
    intersection = len(gt_candidates_set & pred_candidates_set)
    union = len(gt_candidates_set | pred_candidates_set)
    jaccard_candidates = intersection / union

final_score = 0.3 * text_score + 0.3 * jaccard_assertions + 0.4 * jaccard_candidates

print("\n=== METRIC SCORE EVALUATION (LOCAL REAL TEST) ===")
print(f"WER:                 {wer*100:.4f}%  (Score: {text_score*100:.4f} pts)")
print(f"Jaccard Assertions:  {jaccard_assertions*100:.4f}%  (Score: {jaccard_assertions*100:.4f} pts)")
print(f"Jaccard Candidates:  {jaccard_candidates*100:.4f}%  (Score: {jaccard_candidates*100:.4f} pts)")
print(f"Estimated Final Score: {final_score*100:.4f} / 100")
