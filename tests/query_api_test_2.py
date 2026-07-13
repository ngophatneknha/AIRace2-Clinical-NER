import requests
import json
import urllib.parse
import sys

sys.stdout.reconfigure(encoding='utf-8')

def get_icd10_code(term):
    url = f"https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search?sf=code,name&terms={urllib.parse.quote(term)}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        if len(data) >= 4:
            return data[1], data[3]
    except Exception as e:
        print(f"Error: {e}")
    return [], []

print("ICD-10 for 'gastroesophageal reflux':", get_icd10_code("gastroesophageal reflux"))
print("ICD-10 for 'trào ngược dạ dày':", get_icd10_code("trào ngược dạ dày"))
print("ICD-10 for 'tăng huyết áp':", get_icd10_code("tăng huyết áp"))
print("ICD-10 for 'hypertension':", get_icd10_code("hypertension"))
