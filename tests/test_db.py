import json
import sys
import re

# Import functions from process_all.py
from process_all import (
    clean_and_split_concepts,
    advanced_split_concepts,
    is_lifestyle_concept,
    translate_terms_batch,
    locate_positions
)

response_raw = """[
  {"text": "amlodipine", "type": "THUỐC", "assertions": []},
  {"text": "aspirin", "type": "THUỐC", "assertations": []},
  {"text": "metoprolol succinate xl", "type": "THUỐC", "assertions": []},
  {"text": "guaifenesin ml", "type": "THUỐC", "assertations": []},
  {"text": "nystatin oral suspension 5 ml", "type": "THUỐC", "assertations": []},
  {"text": "acetaminophen 325-650 mg", "type": "THUỐC", "assertations": []},
  {"text": "pravastatin", "type": "THUỐC", "assertations": []},
  {"text": "docusate sodium 100 mg", "type": "THUỐC", "assertions": []},
  {"text": "senna 8.6 mg", "type": "THUỐC", "assertations": []},
  {"text": "clonazepam 0.5 mg", "type": "THUỐC", "assertations": []},
  {"text": "clonazepam 1.5 mg", "type": "THUỐC", "assertations": []}
]"""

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

import os
import sys
import json
from process_all import process_file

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

def test():
    sys.stdout.reconfigure(encoding='utf-8')
    temp_file = "sample_test.txt"
    with open(temp_file, "w", encoding="utf-8", newline="") as f:
        f.write(SAMPLE_TEXT)
    try:
        res = process_file(temp_file)
        print("Length of results:", len(res))
        for c in res:
            if "acetaminophen" in c["text"].lower():
                print("Found acetaminophen in process_file result:", c)
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

if __name__ == '__main__':
    test()
