import requests
import json
import urllib.parse

def get_rxnorm_code(drug_name):
    # Try findRxcuiByString
    url = f"https://rxnav.nlm.nih.gov/REST/rxcui.json?name={urllib.parse.quote(drug_name)}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        rxcuis = data.get("idGroup", {}).get("rxnormId", [])
        if rxcuis:
            return rxcuis
    except Exception as e:
        print(f"Error querying RxNorm for {drug_name}: {e}")
    
    # Try getApproximateMatch
    url = f"https://rxnav.nlm.nih.gov/REST/approximateTerm.json?term={urllib.parse.quote(drug_name)}&maxEntries=5"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        candidates = data.get("approximateGroup", {}).get("candidate", [])
        rxcuis = [c.get("rxcui") for c in candidates if c.get("rxcui")]
        if rxcuis:
            return rxcuis
    except Exception as e:
         print(f"Error querying RxNorm approx for {drug_name}: {e}")
         
    return []

def get_icd10_code(term):
    # Query clinicaltables NLM API
    url = f"https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search?terms={urllib.parse.quote(term)}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        # Format of response: [total_results, codes_list, extra_info, names_list]
        if len(data) >= 4:
            codes = data[1]
            return codes
    except Exception as e:
        print(f"Error querying ICD10 for {term}: {e}")
    return []

print("RxNorm code for 'amlodipine 10 mg po daily':", get_rxnorm_code("amlodipine 10 mg po daily"))
print("RxNorm code for 'Chlorpheniramine 0.4 MG/ML':", get_rxnorm_code("Chlorpheniramine 0.4 MG/ML"))
print("RxNorm code for 'aspirin':", get_rxnorm_code("aspirin"))

print("ICD-10 codes for 'trào ngược dạ dày - thực quản':", get_icd10_code("trào ngược dạ dày"))
print("ICD-10 codes for 'hypertension':", get_icd10_code("hypertension"))
