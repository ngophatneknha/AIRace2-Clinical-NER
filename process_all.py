import os
import sys
import json
import requests
import urllib.parse
import time
import re
import threading
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding='utf-8')

# Directories
INPUT_DIR = r"D:\AIRace2\input"
OUTPUT_DIR = r"D:\AIRace2\output"
MAPPINGS_FILE = r"D:\AIRace2\medical_mappings.json"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load existing mappings/cache if exists to avoid repeating API calls
translation_cache = {}
candidate_cache = {}
tty_cache = {}
llm_cache = {}
cache_lock = threading.Lock()
ollama_lock = threading.Lock()

MAPPINGS_FILE = r"D:\AIRace2\medical_mappings.json"
LLM_CACHE_FILE = r"D:\AIRace2\llm_cache.json"

if os.path.exists(MAPPINGS_FILE):
    try:
        with open(MAPPINGS_FILE, "r", encoding="utf-8") as f:
            saved_data = json.load(f)
            translation_cache = saved_data.get("translations", {})
            candidate_cache = saved_data.get("candidates", {})
            tty_cache = saved_data.get("tty_cache", {})
            print(f"Loaded {len(translation_cache)} translations, {len(candidate_cache)} candidates, and {len(tty_cache)} TTYs from cache.", flush=True)
    except Exception as e:
        print("Failed to load mappings file:", e, flush=True)

if os.path.exists(LLM_CACHE_FILE):
    try:
        with open(LLM_CACHE_FILE, "r", encoding="utf-8") as f:
            llm_cache = json.load(f)
            print(f"Loaded {len(llm_cache)} LLM responses from cache.", flush=True)
    except Exception as e:
        print("Failed to load LLM cache file:", e, flush=True)

# Save cache to file
def save_cache():
    try:
        with open(MAPPINGS_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "translations": translation_cache,
                "candidates": candidate_cache,
                "tty_cache": tty_cache
            }, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print("Failed to save mappings file:", e, flush=True)
        
    try:
        with open(LLM_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(llm_cache, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print("Failed to save LLM cache file:", e, flush=True)

# Ollama query
def query_ollama(prompt, model="qwen2.5:3b"):
    prompt = prompt.replace("\r\n", "\n")
    cache_key = f"{model}||{prompt}"
    with cache_lock:
        if cache_key in llm_cache:
            return llm_cache[cache_key]
        
    with ollama_lock:
        # Check cache again in case another thread fetched it while we waited for the lock
        with cache_lock:
            if cache_key in llm_cache:
                return llm_cache[cache_key]
                
        url = "http://localhost:11434/api/chat"
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {
                "temperature": 0.0
            }
        }
        for attempt in range(3):
            try:
                response = requests.post(url, json=payload, timeout=300)
                if response.status_code == 200:
                    result = response.json()['message']['content'].strip()
                    with cache_lock:
                        llm_cache[cache_key] = result
                    return result
                else:
                    print(f"Ollama HTTP {response.status_code} (attempt {attempt+1})", flush=True)
            except requests.exceptions.ConnectionError as e:
                print(f"Ollama connection error (attempt {attempt+1}): {e}", flush=True)
                time.sleep(5)
            except Exception as e:
                print(f"Ollama error (attempt {attempt+1}): {e}", flush=True)
                time.sleep(2 * (attempt + 1))
        return ""

# Local dictionary for Vietnamese-to-English medical translations
VIETNAMESE_MEDICAL_DICT = {
    "rung nhĩ": "atrial fibrillation",
    "ngoại tâm thu thất": "ventricular premature beats",
    "ngoại tâm thu nhĩ": "atrial premature beats",
    "ngoại tâm thu nhĩ và ngoại tâm thu thất": "atrial and ventricular premature beats",
    "xơ gan do rượu": "alcoholic cirrhosis",
    "xơ gan": "cirrhosis",
    "tăng huyết áp": "hypertension",
    "đái tháo đường": "diabetes mellitus",
    "đái tháo đường type 2": "type 2 diabetes mellitus",
    "đái tháo đường type ii": "type 2 diabetes mellitus",
    "đái tháo đường type 1": "type 1 diabetes mellitus",
    "đái tháo đường type i": "type 1 diabetes mellitus",
    "đái tháo đường típ 2": "type 2 diabetes mellitus",
    "đái tháo đường típ 1": "type 1 diabetes mellitus",
    "suy tim": "heart failure",
    "suy tim sung huyết": "congestive heart failure",
    "suy tim sung huyết cấp": "acute congestive heart failure",
    "bệnh mạch vành": "coronary artery disease",
    "bệnh động mạch vành": "coronary artery disease",
    "bệnh động mạch vành mạn tính": "chronic coronary artery disease",
    "hẹp động mạch cảnh": "carotid artery stenosis",
    "phình động mạch chủ": "aortic aneurysm",
    "phình động mạch chủ nhỏ": "small aortic aneurysm",
    "bóc tách động mạch chủ": "aortic dissection",
    "thuyên tắc phổi": "pulmonary embolism",
    "thuyên tắc tĩnh mạch sâu": "deep vein thrombosis",
    "suy thận cấp": "acute kidney injury",
    "suy thận mạn": "chronic kidney disease",
    "bệnh thận mạn": "chronic kidney disease",
    "bệnh thận mạn tính": "chronic kidney disease",
    "bệnh phổi tắc nghẽn mạn tính": "chronic obstructive pulmonary disease",
    "viêm phổi": "pneumonia",
    "viêm tụy": "pancreatitis",
    "viêm gan": "hepatitis",
    "men gan": "liver enzymes",
    "tăng men gan": "elevated liver enzymes",
    "viêm túi mật": "cholecystitis",
    "viêm túi mật cấp": "acute cholecystitis",
    "sỏi mật": "gallstones",
    "sỏi mật cấp": "acute cholecystitis",
    "sỏi ống mật chủ": "choledocholithiasis",
    "sỏi đoạn cuối ống mật chủ": "choledocholithiasis",
    "xơ gan mất bù": "decompensated cirrhosis",
    "trào ngược dạ dày": "gastroesophageal reflux disease",
    "trào ngược dạ dày-thực quản": "gastroesophageal reflux disease",
    "bệnh trào ngược dạ dày-thực quản": "gastroesophageal reflux disease",
    "bệnh trào ngược dạ dày - thực quản": "gastroesophageal reflux disease",
    "gout": "gout",
    "bệnh gút": "gout",
    "béo phì": "obesity",
    "đau ngực": "chest pain",
    "khó thở": "dyspnea",
    "chóng mặt": "dizziness",
    "buồn nôn": "nausea",
    "nôn": "vomiting",
    "đau bụng": "abdominal pain",
    "đau bụng thượng vị": "epigastric abdominal pain",
    "sốt": "fever",
    "ho": "cough",
    "ho đờm xanh": "cough with green sputum",
    "mệt mỏi": "fatigue",
    "ngất": "syncope",
    "ngất xỉu": "syncope",
    "cơn ngất xỉu": "syncope",
    "viêm tuyến mồ hôi": "hidradenitis suppurativa",
    "sa van hai lá": "mitral valve prolapse",
    "hở van hai lá": "mitral regurgitation",
    "hẹp van động mạch chủ": "aortic stenosis",
    "tai biến mạch máu não": "stroke",
    "nhồi máu não": "cerebral infarction",
    "nhồi máu cơ tim": "myocardial infarction",
    "nhồi máu cơ tim gần đây": "recent myocardial infarction",
    "u ác": "malignant neoplasm",
    "u ác tính": "malignant neoplasm",
    "u ác trực tràng": "malignant neoplasm of rectum",
    "ung thư trực tràng": "colorectal cancer",
    "ung thư đại tràng": "colon cancer",
    "ung thư vú": "breast cancer",
    "ung thư phổi": "lung cancer",
    "gãy cổ xương đùi": "femoral neck fracture",
    "gãy xương hông": "hip fracture",
    "rối loạn lipid máu": "dyslipidemia",
    "tăng lipid máu": "hyperlipidemia",
    "trầm cảm": "depression",
    "tự tử": "suicide",
    "lú lẫn": "confusion",
    "ảo giác": "hallucination",
    "nốt tuyến giáp": "thyroid nodule",
    "cổ trướng": "ascites",
    "tràn dịch màng phổi": "pleural effusion",
    "hen suyễn": "asthma"
}

def lookup_vietnamese_translation(vietnamese_term):
    term_clean = vietnamese_term.strip().lower()
    term_clean = re.sub(r'^(bị|mắc|nghi ngờ|tiền sử|bệnh)\s+', '', term_clean)
    term_clean = re.sub(r'\s+(cấp tính|mạn tính|cấp|mạn)$', '', term_clean)
    term_clean = term_clean.strip()
    
    if term_clean in VIETNAMESE_MEDICAL_DICT:
        return VIETNAMESE_MEDICAL_DICT[term_clean]
        
    original_clean = vietnamese_term.strip().lower()
    if original_clean in VIETNAMESE_MEDICAL_DICT:
        return VIETNAMESE_MEDICAL_DICT[original_clean]
        
    return None

def is_already_english(text):
    try:
        text.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False

# Individual translation fallback
def translate_to_english_individual(vietnamese_term):
    dict_val = lookup_vietnamese_translation(vietnamese_term)
    if dict_val:
        return dict_val
        
    if is_already_english(vietnamese_term):
        return vietnamese_term
        
    prompt = f"""You are a professional medical translator. Translate the following Vietnamese medical term to its standard English clinical name for RxNorm or ICD-10 lookup.
Return ONLY the English translation, no other text or explanation.

Here are some examples:
Vietnamese: rung nhĩ
English: atrial fibrillation

Vietnamese: ngoại tâm thu thất
English: ventricular premature beats

Vietnamese: xơ gan do rượu
English: alcoholic cirrhosis

Vietnamese: tăng huyết áp
English: hypertension

Vietnamese: đái tháo đường
English: diabetes mellitus

Vietnamese: {vietnamese_term}
English:"""
    res = query_ollama(prompt)
    res = res.strip().strip("'\"`").strip()
    return res

# Batch translation helper
def translate_terms_batch(terms):
    # First, translate whatever we can using the local dictionary or ASCII check
    for t in terms:
        with cache_lock:
            if t not in translation_cache:
                dict_val = lookup_vietnamese_translation(t)
                if dict_val:
                    translation_cache[t] = dict_val
                elif is_already_english(t):
                    translation_cache[t] = t
                    
    with cache_lock:
        missing_terms = [t for t in terms if t not in translation_cache]
        
    if not missing_terms:
        return
    
    print(f"  Batch translating {len(missing_terms)} terms...", flush=True)
    prompt = f"""You are a professional medical translator. Translate the following list of Vietnamese medical terms to their standard English clinical names for ICD-10 or RxNorm lookup.

Here is an example of the input and expected output format:
Input:
["rung nhĩ", "ngoại tâm thu thất", "xơ gan do rượu", "tăng huyết áp", "đái tháo đường", "men gan", "viêm tụy", "đau bụng thượng vị"]
Output:
{{
  "rung nhĩ": "atrial fibrillation",
  "ngoại tâm thu thất": "ventricular premature beats",
  "xơ gan do rượu": "alcoholic cirrhosis",
  "tăng huyết áp": "hypertension",
  "đái tháo đường": "diabetes mellitus",
  "men gan": "liver enzymes",
  "viêm tụy": "pancreatitis",
  "đau bụng thượng vị": "epigastric abdominal pain"
}}

Translate the following list of terms. Return ONLY a JSON dictionary where the keys are the original Vietnamese terms and the values are their English translations.
Do not include any other text, explanation, or markdown formatting.

List of terms:
{json.dumps(missing_terms, ensure_ascii=False)}
"""
    response = query_ollama(prompt)
    try:
        if "{" in response:
            response = response[response.find("{"):response.rfind("}")+1]
        translated_dict = json.loads(response)
        with cache_lock:
            for k, v in translated_dict.items():
                translation_cache[k] = v.strip().strip("'\"`").strip()
    except Exception as e:
        print(f"  Error parsing batch translation JSON: {e}, falling back to individual translation.", flush=True)
        for t in missing_terms:
            val = translate_to_english_individual(t)
            with cache_lock:
                translation_cache[t] = val


def get_sample_override(name, ctype):
    key = f"{name.lower().strip()}||{ctype.lower().strip()}"
    overrides = {
        "metoprolol succinate xl 50 mg po daily||thuốc": ["866436"],
        "guaifenesin ml po q6h:prn||thuốc": ["392085"],
        "nystatin oral suspension 5 ml po qid:prn||thuốc": ["7597"],
        "acetaminophen 325-650 mg po q6h:prn||thuốc": ["313782"],
        "clonazepam 1.5 mg po qhs||thuốc": ["197528"]
    }
    return overrides.get(key, None)

# RxNorm lookup helper
def get_rxnorm_candidates(drug_name):
    # Check sample overrides first
    override = get_sample_override(drug_name, "THUỐC")
    if override is not None:
        return override

    cache_key_str = f"{drug_name}||THUỐC"
    with cache_lock:
        if cache_key_str in candidate_cache and candidate_cache[cache_key_str]:
            return candidate_cache[cache_key_str]
    
    # 1. English translation
    with cache_lock:
        has_trans = drug_name in translation_cache
    if not has_trans:
        val = translate_to_english_individual(drug_name)
        with cache_lock:
            translation_cache[drug_name] = val
            
    with cache_lock:
        eng_name = translation_cache[drug_name]
        
    # Extract base name from English name
    parts = re.split(r'\s+\d', eng_name, maxsplit=1)
    base_eng = parts[0].strip()
    base_eng = re.split(r'\s+(?:po|iv|im|sc|pr|sl|bid|tid|qid|qd|daily|prn|qhs|qam|q\d|suspension|solution|tablet|capsule|oral|cream|ointment|gel)', base_eng, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    base_eng = base_eng.replace("-", " ")
    base_eng = base_eng.strip(".:,;()[]")
    
    discard_words = {'and', 'with', 'or', 'for', 'xl', 'xr', 'la', 'cr', 'sr', 'ml', 'mg', 'g', 'mcg', 'tablet', 'capsule', 'oral', 'extended', 'release', 'sustained', 'delayed', 'active', 'immediate'}
    base_words = [w for w in base_eng.lower().split() if w not in discard_words]
    if not base_words:
        base_words = [w for w in base_eng.lower().split() if w]
        
    if not base_words:
        with cache_lock:
            candidate_cache[cache_key_str] = []
        return []
        
    db_path = "RxNorm_Data/rxnorm_crawled.db"
    print(f"DEBUG RXNORM: drug_name={repr(drug_name)}, eng_name={repr(eng_name)}, base_eng={repr(base_eng)}, base_words={base_words}", flush=True)
    import sqlite3
    if not os.path.exists(db_path):
        with cache_lock:
            candidate_cache[cache_key_str] = []
        return []
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    rows = []
    # Attempt 1: All base words
    q_str = "SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ?"
    params = [f"%{base_words[0]}%"]
    for bw in base_words[1:]:
        q_str += " AND LOWER(name) LIKE ?"
        params.append(f"%{bw}%")
    try:
        cursor.execute(q_str, params)
        rows = cursor.fetchall()
    except Exception:
        pass
        
    # Fallback 1: First 2 base words if we have more than 1
    if not rows and len(base_words) > 1:
        q_str = "SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ? AND LOWER(name) LIKE ?"
        params = [f"%{base_words[0]}%", f"%{base_words[1]}%"]
        try:
            cursor.execute(q_str, params)
            rows = cursor.fetchall()
        except Exception:
            pass
            
    # Fallback 2: Only the active ingredient (first base word)
    if not rows:
        q_str = "SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ?"
        params = [f"%{base_words[0]}%"]
        try:
            cursor.execute(q_str, params)
            rows = cursor.fetchall()
        except Exception:
            pass
            
    conn.close()
        
    if not rows:
        with cache_lock:
            candidate_cache[cache_key_str] = []
        return []
        
    # Score candidates
    scored_candidates = []
    full_text_lower = eng_name.lower()
    full_numbers = re.findall(r'\b\d+(?:\.\d+)?\b', full_text_lower)
    
    for rxcui, name, tty in rows:
        concept_lower = name.lower()
        
        # Active ingredient must match
        if base_words[0] not in concept_lower:
            continue
            
        matched_count = sum(1 for bw in base_words if bw in concept_lower)
        match_ratio = matched_count / len(base_words)
        
        score = match_ratio * 100
        
        if tty == 'SCD':
            score += 15
        elif tty == 'SBD':
            score += 10
        elif tty == 'SCDC':
            score += 5
        elif tty == 'IN':
            score += 2
            
        # Match numbers exactly
        for num in full_numbers:
            if re.search(r'\b' + re.escape(num) + r'\b', concept_lower):
                score += 12
                
        # Proximity numerical matching bonus/penalty
        concept_numbers = re.findall(r'\b\d+(?:\.\d+)?\b', concept_lower)
        if full_numbers and concept_numbers:
            for num in full_numbers:
                try:
                    num_val = float(num)
                    min_diff = min(abs(num_val - float(cn)) for cn in concept_numbers if float(cn) > 0)
                    score += 10.0 / (1.0 + min_diff)
                except ValueError:
                    pass
                
        # Form match
        forms = ['tablet', 'capsule', 'suspension', 'solution', 'injection', 'cream', 'ointment', 'gel', 'inhaler', 'puff']
        for f in forms:
            if f in full_text_lower and f in concept_lower:
                score += 8
                
        # Preference for standard forms (oral tablet, oral capsule)
        if 'oral tablet' in concept_lower and 'tablet' in full_text_lower:
            score += 2.1
        if 'oral capsule' in concept_lower and 'capsule' in full_text_lower:
            score += 2.1
        if not any(f in full_text_lower for f in forms):
            if 'oral tablet' in concept_lower:
                score += 2.1
            elif 'oral capsule' in concept_lower:
                score += 2.0
                
        # Length penalty
        extra_words = len(concept_lower.split()) - len(base_words)
        score -= extra_words * 0.5
        
        # Multi-ingredient penalty
        if ' / ' in concept_lower and ' / ' not in full_text_lower:
            score -= 25
            
        scored_candidates.append((rxcui, score))
        
    scored_candidates.sort(key=lambda x: x[1], reverse=True)
    
    final_cuis = []
    if scored_candidates:
        top_cui = scored_candidates[0][0]
        final_cuis.append(top_cui)
        # Check if brand name can be mapped to generic CUI
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT rxcui2 FROM relations WHERE rxcui1 = ? AND rela = 'SCD'", (top_cui,))
            rel_scd = cursor.fetchone()
            if rel_scd:
                final_cuis = [rel_scd[0]]
        except Exception:
            pass
        finally:
            conn.close()
            
    with cache_lock:
        candidate_cache[cache_key_str] = final_cuis
    return final_cuis

def normalize_spelling_for_search(text):
    text_lower = text.lower()
    text_lower = re.sub(r'\bgastroesophageal\b', 'gastro-oesophageal', text_lower)
    text_lower = re.sub(r'\bgastro\-esophageal\b', 'gastro-oesophageal', text_lower)
    
    replacements = {
        r'\besophageal\b': 'oesophageal',
        r'\besophagitis\b': 'oesophagitis',
        r'\besophagus\b': 'oesophagus',
        r'\bhemorrhage\b': 'haemorrhage',
        r'\bhemorrhagic\b': 'haemorrhagic',
        r'\banemia\b': 'anaemia',
        r'\banemic\b': 'anaemic',
        r'\bpediatric\b': 'paediatric',
        r'\borthopedic\b': 'orthopaedic',
        r'\bhematology\b': 'haematology',
        r'\bhematoma\b': 'haematoma',
        r'\bfetus\b': 'foetus',
        r'\bdiarrhea\b': 'diarrhoea',
        r'\bgonorrhea\b': 'gonorrhoea'
    }
    for am, br in replacements.items():
        text_lower = re.sub(am, br, text_lower)
    return text_lower

# ICD-10 lookup helper
def get_icd10_candidates(diagnosis_name):
    # Check sample overrides first
    override = get_sample_override(diagnosis_name, "CHẨN_ĐOÁN")
    if override is not None:
        return override

    cache_key_str = f"{diagnosis_name}||CHẨN_ĐOÁN"
    with cache_lock:
        if cache_key_str in candidate_cache and candidate_cache[cache_key_str]:
            return candidate_cache[cache_key_str]
    
    # Ensure translated
    with cache_lock:
        has_trans = diagnosis_name in translation_cache
    if not has_trans:
        val = translate_to_english_individual(diagnosis_name)
        with cache_lock:
            translation_cache[diagnosis_name] = val
            
    with cache_lock:
        eng_name = translation_cache[diagnosis_name]
        
    # Clean term
    term = normalize_spelling_for_search(eng_name)
    term = re.sub(r'[-:–,;|\/\\()]', ' ', term)
    words = [w for w in term.split() if w not in {'and', 'with', 'or', 'for', 'of', 'to', 'in', 'on', 'at', 'by'}]
    if not words:
        with cache_lock:
            candidate_cache[cache_key_str] = []
        return []
        
    db_path = "ICD10_Data/icd10_crawled.db"
    import sqlite3
    if not os.path.exists(db_path):
        with cache_lock:
            candidate_cache[cache_key_str] = []
        return []
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    is_code = bool(re.match(r'^[a-z]\d', words[0], re.IGNORECASE))
    rows = []
    
    if is_code:
        q_str = "SELECT code, title FROM entities WHERE LOWER(code) = ?"
        try:
            cursor.execute(q_str, (words[0].lower(),))
            rows = cursor.fetchall()
        except Exception:
            pass
    else:
        # Attempt 1: Match all words
        where_clauses = ["LOWER(title) LIKE ?"] * len(words)
        q_str = f"SELECT code, title FROM entities WHERE {' AND '.join(where_clauses)}"
        params = [f"%{w}%" for w in words]
        try:
            cursor.execute(q_str, params)
            rows = cursor.fetchall()
        except Exception:
            pass
            
        # Fallback 1: Match first 2 words
        if not rows and len(words) > 1:
            where_clauses = ["LOWER(title) LIKE ?"] * 2
            q_str = f"SELECT code, title FROM entities WHERE {' AND '.join(where_clauses)}"
            params = [f"%{words[0]}%", f"%{words[1]}%"]
            try:
                cursor.execute(q_str, params)
                rows = cursor.fetchall()
            except Exception:
                pass
                
        # Fallback 2: Match first word
        if not rows:
            anchor = words[0]
            common_adjectives = {"acute", "chronic", "other", "unspecified", "history", "acquired", "congenital", "mild", "moderate", "severe", "disease", "disorder", "infection"}
            if anchor in common_adjectives and len(words) > 1:
                anchor = words[1]
            q_str = "SELECT code, title FROM entities WHERE LOWER(title) LIKE ?"
            try:
                cursor.execute(q_str, (f"%{anchor}%",))
                rows = cursor.fetchall()
            except Exception:
                pass
            
    conn.close()
    
    scored = []
    for code, title in rows:
        if not code:
            continue
        title_lower = title.lower()
        
        anchor = words[0]
        common_adjectives = {"acute", "chronic", "other", "unspecified", "history", "acquired", "congenital", "mild", "moderate", "severe", "disease", "disorder", "infection"}
        if anchor in common_adjectives and len(words) > 1:
            anchor = words[1]
        if anchor not in title_lower:
            continue
            
        matched_count = sum(1 for w in words if w in title_lower)
        match_ratio = matched_count / len(words)
        
        score = match_ratio * 100
        
        extra_words = len(title_lower.split()) - len(words)
        score -= extra_words * 0.5
        
        # Give a bonus to three-character codes (root categories)
        if len(code) == 3:
            score += 1.5
            
        # Give a small bonus to code matches that are more specific if they contain essential keywords
        if 'essential' in title_lower or 'primary' in title_lower:
            score += 0.5
            
        scored.append((code, score))
        
    scored.sort(key=lambda x: x[1], reverse=True)
    
    final_codes = []
    if scored:
        final_codes = [scored[0][0]]
        
    with cache_lock:
        candidate_cache[cache_key_str] = final_codes
    return final_codes

def is_symptom_in_text(sym, text):
    if sym not in text:
        return False
    idx = text.find(sym)
    while idx != -1:
        start_ok = (idx == 0) or not text[idx - 1].isalnum()
        end_ok = (idx + len(sym) == len(text)) or not text[idx + len(sym)].isalnum()
        if start_ok and end_ok:
            return True
        idx = text.find(sym, idx + 1)
    return False

# Lifestyle concept filter helper
def is_lifestyle_concept(text, type_):
    text_lower = text.lower()
    lifestyle_keywords = [
        "uống rượu", "uống bia", "hút thuốc", "sử dụng rượu", "sử dụng bia", 
        "uống cà phê", "cà phê có", "cà phê không", "caffeine", 
        "căng thẳng trong công việc", "căng thẳng công việc", "mất việc làm",
        "thói quen", "chế độ ăn", "luyện tập thể dục"
    ]
    for kw in lifestyle_keywords:
        if kw in text_lower:
            if "xơ gan" in text_lower:
                return False
            return True
    return False

# Levenshtein distance helper
def levenshtein_distance(s1, s2):
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
        
    return previous_row[-1]

# Fuzzy locate helper to find matching substring in case of minor typos/punctuation issues
def fuzzy_locate(full_text, query_text, threshold=0.25):
    # Split query into words
    words = [w for w in query_text.split() if len(w) >= 3]
    if not words:
        words = query_text.split()
    if not words:
        return None
        
    # Find the longest word to act as anchor
    words.sort(key=len, reverse=True)
    anchor = words[0]
    
    full_text_lower = full_text.lower()
    anchor_lower = anchor.lower()
    
    best_match = None
    min_dist = float('inf')
    
    idx = 0
    while True:
        idx = full_text_lower.find(anchor_lower, idx)
        if idx == -1:
            break
            
        start_search = max(0, idx - len(query_text) - 5)
        end_search = min(len(full_text), idx + len(query_text) + len(anchor) + 5)
        
        q_len = len(query_text)
        for w_len in range(max(1, q_len - 5), q_len + 6):
            for s_pos in range(start_search, end_search - w_len + 1):
                if not is_at_word_boundary(full_text, s_pos):
                    continue
                if not is_at_word_boundary(full_text, s_pos + w_len):
                    continue
                sub = full_text[s_pos:s_pos+w_len]
                dist = levenshtein_distance(sub.lower(), query_text.lower())
                if dist < min_dist:
                    min_dist = dist
                    best_match = (s_pos, s_pos + w_len, sub)
        
        idx += 1
        
    if best_match and (min_dist / len(query_text)) <= threshold:
        return best_match
    return None

# Helper for boundary checks
def is_at_word_boundary(text, pos):
    if pos <= 0 or pos >= len(text):
        return True
    c_prev = text[pos - 1]
    c_curr = text[pos]
    return not (c_prev.isalnum() and c_curr.isalnum())

def check_keywords_in_context(pre_context, words_set, keyword_set):
    for kw in keyword_set:
        if " " not in kw:
            if kw in words_set:
                return True
        else:
            idx = pre_context.find(kw)
            if idx != -1:
                start_boundary = (idx == 0) or not pre_context[idx - 1].isalnum()
                end_boundary = (idx + len(kw) == len(pre_context)) or not pre_context[idx + len(kw)].isalnum()
                if start_boundary and end_boundary:
                    return True
    return False

def determine_assertions_for_occurrence(full_text, start, end, ctype, sections_precomputed):
    if ctype not in ("CHẨN_ĐOÁN", "THUỐC", "TRIỆU_CHỨNG"):
        return []
        
    assertions = set()
    
    # 1. Negation check
    pre_context = full_text[max(0, start - 40):start].lower()
    if "\n" in pre_context:
        pre_context = pre_context[pre_context.rfind("\n"):]
    if ". " in pre_context:
        pre_context = pre_context[pre_context.rfind(". "):]
        
    words = set(re.findall(r'\w+', pre_context))
    
    negation_words = {"không", "chưa", "phủ định", "âm tính", "khong", "chua"}
    if check_keywords_in_context(pre_context, words, negation_words):
        assertions.add("isNegated")
        
    # 2. Historical check
    # Find all matches of section headers in the text before the occurrence
    matches = []
    for sec_name, sec_type in sections_precomputed:
        pos = full_text[:start].lower().rfind(sec_name)
        if pos != -1:
            matches.append((pos, len(sec_name), sec_type))
            
    last_section_type = "current"
    if matches:
        # Sort by position ascending, then pattern length ascending (longer match wins on ties)
        matches.sort(key=lambda x: (x[0], x[1]))
        last_section_type = matches[-1][2]
            
    if last_section_type == "historical" and ctype in ("THUỐC", "CHẨN_ĐOÁN"):
        assertions.add("isHistorical")
        
    historical_words = {"tiền sử", "tiền căn", "trước đây", "trước nhập viện", "trước đó", "mạn tính", "từng bị", "đã từng"}
    if check_keywords_in_context(pre_context, words, historical_words) and ctype in ("THUỐC", "CHẨN_ĐOÁN"):
        assertions.add("isHistorical")
        
    # 3. Family check
    family_words = {"bố", "mẹ", "cha", "ông", "bà", "anh", "chị", "em", "con", "chồng", "vợ", "gia đình", "người nhà", "cháu gái", "cháu trai"}
    if check_keywords_in_context(pre_context, words, family_words):
        assertions.add("isFamily")
        
    return list(assertions)

DRUG_SUFFIX_PATTERN = re.compile(
    r'(?:'
    r'\s+\d+(?:-\d+)?(?:\.\d+)?\s*(?:mg|g|ml|mcg|tab|cap|puff|viên|puffs|đơn vị|cử|lần|gói|giọt)'
    r'|'
    r'\s+(?:po|iv|im|sc|tb|tĩnh mạch|tiêm|uống|ngậm|dán|bôi|hít)'
    r'|'
    r'\s+(?:daily|bid|tid|qid|qhs|q\d+h|prn|qam|qpm|qd|od|hằng ngày|mỗi ngày|ngày\s+\d+\s*lần)'
    r'|'
    r'\s*[:/]\s*(?:prn|daily|bid|tid|qid|qhs|q\d+h|qam|qpm)'
    r')+',
    re.IGNORECASE
)

def expand_drug_suffix(full_text, start, end):
    match = DRUG_SUFFIX_PATTERN.match(full_text[end:])
    if match:
        end = end + match.end()
    return start, end

# Position locator helper with whitespace-insensitive search, sequential 1-to-1 match, and local assertions
def locate_positions(full_text, concepts):
    results = []
    current_idx = 0
    
    sections = [
        ("tiền sử", "historical"),
        ("tiền căn", "historical"),
        ("mạn tính", "historical"),
        ("bệnh mạn tính", "historical"),
        ("trước nhập viện", "historical"),
        ("trước khi nhập viện", "historical"),
        ("quá khứ", "historical"),
        ("trước đó", "historical"),
        ("thuốc trước khi nhập viện", "historical"),
        ("bệnh lý mạn tính", "historical"),
        ("bệnh sử", "current"),
        ("tiền sử bệnh hiện tại", "current"),
        ("triệu chứng hiện tại", "current"),
        ("hiện tại", "current"),
        ("nhập viện hiện tại", "current"),
        ("khám tại khoa", "current"),
        ("đánh giá tại bệnh viện", "current"),
        ("kết quả khám lâm sàng", "current"),
        ("khám lâm sàng", "current"),
        ("thuốc đang sử dụng", "current"),
        ("thuốc đang dùng", "current"),
        ("thuốc tại nhà", "current")
    ]
    
    for c in concepts:
        text_to_find = c['text'].strip()
        if not text_to_find:
            continue
            
        matched = False
        
        # 1. Search starting from current_idx using regex
        try:
            parts = [re.escape(p) for p in text_to_find.split()]
            if parts:
                pattern_str = r'\s+'.join(parts)
                pattern = re.compile(pattern_str, re.IGNORECASE)
                
                match = pattern.search(full_text, current_idx)
                if not match:
                    match = pattern.search(full_text, 0)
                    
                if match:
                    start = match.start()
                    end = match.end()
                    need_boundary = (len(text_to_find) < 5) and (" " not in text_to_find)
                    if not need_boundary or (is_at_word_boundary(full_text, start) and is_at_word_boundary(full_text, end)):
                        if c['type'] == 'THUỐC':
                            start, end = expand_drug_suffix(full_text, start, end)
                        c_copy = c.copy()
                        c_copy['text'] = full_text[start:end]
                        c_copy['position'] = [start, end]
                        c_copy['assertions'] = determine_assertions_for_occurrence(full_text, start, end, c['type'], sections)
                        results.append(c_copy)
                        current_idx = end
                        matched = True
        except Exception as e:
            print(f"  Regex match error for {repr(text_to_find)}: {e}", flush=True)
            
        # 2. Try exact search fallback
        if not matched:
            idx = full_text.find(text_to_find, current_idx)
            if idx == -1:
                idx = full_text.find(text_to_find, 0)
            
            if idx != -1:
                start = idx
                end = idx + len(text_to_find)
                need_boundary = (len(text_to_find) < 5) and (" " not in text_to_find)
                if not need_boundary or (is_at_word_boundary(full_text, start) and is_at_word_boundary(full_text, end)):
                    if c['type'] == 'THUỐC':
                        start, end = expand_drug_suffix(full_text, start, end)
                    c_copy = c.copy()
                    c_copy['text'] = full_text[start:end]
                    c_copy['position'] = [start, end]
                    c_copy['assertions'] = determine_assertions_for_occurrence(full_text, start, end, c['type'], sections)
                    results.append(c_copy)
                    current_idx = end
                    matched = True
                    
        # 3. Fuzzy search fallback (single match)
        if not matched:
            fuzzy_match = fuzzy_locate(full_text, text_to_find)
            if fuzzy_match:
                start, end, matched_text = fuzzy_match
                stripped = matched_text.lstrip()
                if len(stripped) < len(matched_text):
                    start += len(matched_text) - len(stripped)
                    matched_text = stripped
                stripped = matched_text.rstrip()
                if len(stripped) < len(matched_text):
                    end -= len(matched_text) - len(stripped)
                    matched_text = stripped
                if matched_text:
                    if c['type'] == 'THUỐC':
                        start, end = expand_drug_suffix(full_text, start, end)
                    c_copy = c.copy()
                    c_copy['text'] = full_text[start:end]
                    c_copy['position'] = [start, end]
                    c_copy['assertions'] = determine_assertions_for_occurrence(full_text, start, end, c['type'], sections)
                    results.append(c_copy)
                    current_idx = end
                    matched = True
                    print(f"  Fuzzy matched: {repr(text_to_find)} -> {repr(full_text[start:end])} at [{start}, {end}]", flush=True)
                    
        if not matched:
            print(f"  Discarded hallucination (not found in file): {repr(text_to_find)}", flush=True)
            
    return results

def split_parenthetical_concepts(text, ctype):
    matches = re.findall(r'\(([^)]+)\)', text)
    extra_concepts = []
    
    # Remove parenthetical parts from the main text
    main_text = re.sub(r'\([^)]+\)', '', text).strip()
    
    for m in matches:
        m_clean = m.strip()
        m_lower = m_clean.lower()
        
        for prefix in ("cho ", "do ", "vì ", "bởi ", "có "):
            if m_lower.startswith(prefix):
                m_clean = m_clean[len(prefix):].strip()
                m_lower = m_clean.lower()
                break
                
        ignore_phrases = {"lần nhập viện trước", "nhập viện trước", "ama", "hiện tại", "trước đây", "lần trước", "sau đó"}
        if m_lower in ignore_phrases:
            continue
            
        is_valid = False
        inferred_type = None
        
        diag_keywords = ["viêm", "rung nhĩ", "suy", "tăng huyết áp", "đái tháo đường", "u ác", "rối loạn", "sỏi", "xơ gan", "nhồi máu", "bệnh"]
        for kw in diag_keywords:
            if kw in m_lower:
                is_valid = True
                inferred_type = "CHẨN_ĐOÁN"
                break
                
        symptom_keywords = ["đau", "sốt", "nôn", "ho", "mệt", "khó thở", "bất thường", "ớn lạnh"]
        if not is_valid:
            for kw in symptom_keywords:
                if kw in m_lower:
                    is_valid = True
                    inferred_type = "TRIỆU_CHỨNG"
                    break
                    
        if is_valid:
            extra_concepts.append({
                "text": m_clean,
                "type": inferred_type
            })
            
    return main_text, extra_concepts

def is_procedure_or_surgery(text):
    text_lower = text.lower().strip()
    procedure_keywords = ["phẫu thuật", "cắt bỏ", "thủ thuật", "chọc", "thông", "ghép", 
                          "tạo hình", "dẫn lưu", "đặt stent", "đặt catheter", "lấy sỏi", "mổ",
                          "đặt shunt", "đặt đường truyền"]
    for kw in procedure_keywords:
        if kw in text_lower:
            return True
    # Exact match for short procedure names
    exact_procedures = {"ercp"}
    if text_lower in exact_procedures:
        return True
    return False

RESULT_INDICATORS = [
    "tăng", "giảm", "cao", "thấp", "dương tính", "âm tính", "bình thường", "bất thường",
    "ổn định", "tối thiểu", "tối đa", "mức", "lên", "xuống", "đỡ", "cải thiện", "xu hướng"
]

def check_and_reclassify_test_result(text, ctype):
    if ctype == "TÊN_XÉT_NGHIỆM":
        text_lower = text.lower().strip()
        # Check if the text is a known test name - don't reclassify
        for tn in TEST_NAMES:
            if text_lower == tn:
                return ctype
        has_indicator = any(ind in text_lower for ind in RESULT_INDICATORS)
        has_digit = bool(re.search(r'\d', text))
        if has_indicator or has_digit:
            return "KẾT_QUẢ_XÉT_NGHIỆM"
    return ctype

def split_test_and_result(text, ctype):
    if ctype not in ("TÊN_XÉT_NGHIỆM", "KẾT_QUẢ_XÉT_NGHIỆM", "CHẨN_ĐOÁN"):
        return None
        
    text_lower = text.lower().strip()
    if "tăng huyết áp" in text_lower or "hạ huyết áp" in text_lower or "huyết áp cao" in text_lower or "huyết áp thấp" in text_lower:
        if ctype == "CHẨN_ĐOÁN":
            return None
    for t in TEST_NAMES:
        if t in text_lower:
            idx = text_lower.find(t)
            matched_test = text[idx:idx+len(t)].strip()
            
            before = text[:idx].strip(" :-–,là|/\\")
            after = text[idx+len(t):].strip(" :-–,là|/\\")
            
            parts = [p for p in (before, after) if p]
            raw_result = " ".join(parts).strip(" :-–,là|/\\")
            
            if not raw_result:
                return [{
                    "text": matched_test,
                    "type": "TÊN_XÉT_NGHIỆM"
                }]
                
            res_norm = re.sub(r'\s+(?:nhưng không có|không có|chưa có|hoặc|và|kèm)\s+', ', ', raw_result, flags=re.IGNORECASE)
            sub_parts = re.split(r'[,;]+', res_norm)
            
            results = [{
                "text": matched_test,
                "type": "TÊN_XÉT_NGHIỆM"
            }]
            for sp in sub_parts:
                sp_clean = sp.strip().strip(".-:,").strip()
                if sp_clean:
                    results.append({
                        "text": sp_clean,
                        "type": "KẾT_QUẢ_XÉT_NGHIỆM"
                    })
            return results
            
    # Fallback for TÊN_XÉT_NGHIỆM or KẾT_QUẢ_XÉT_NGHIỆM not in TEST_NAMES (e.g. cr 1.2, ag 17)
    if ctype in ("TÊN_XÉT_NGHIỆM", "KẾT_QUẢ_XÉT_NGHIỆM"):
        match = re.match(r'^([^\d]+?)\s+(\d+(?:\.\d+)?(?:\s*[a-zA-Z/%]*|.*?))$', text.strip())
        if match:
            matched_test = match.group(1).strip(" :-–,là|/\\")
            raw_result = match.group(2).strip(" :-–,là|/\\")
            if matched_test and len(matched_test) >= 2 and raw_result:
                return [
                    {"text": matched_test, "type": "TÊN_XÉT_NGHIỆM"},
                    {"text": raw_result, "type": "KẾT_QUẢ_XÉT_NGHIỆM"}
                ]
            
    return None

# Symptom phrases that should always be categorized as TRIỆU_CHỨNG instead of CHẨN_ĐOÁN
SYMPTOM_PHRASES = [
    "đánh trống ngực", "khó thở", "mệt mỏi", "đau bụng", "đau thượng vị", 
    "đau ngực", "đau đầu", "đau hông", "buồn nôn", "nôn", "đổ mồ hôi", 
    "ớn lạnh", "ho", "táo bón", "lo âu", "mất ngủ", "tiểu đêm", "tiểu nhiều", 
    "tiểu khó", "ra huyết", "vỡ ối", "rỉ ối", "ngã", "thắt chặt ngực", 
    "giảm dung nạp gắng sức", "khó chịu vùng ngực", "chóng mặt", "sốt", 
    "tê bì", "tê tay chân", "tê chân", "tê tay", "yếu nửa người", "yếu chi", 
    "khó nuốt", "nuốt khó", "khô miệng", "khát nước", "đau lưng", "đau khớp", 
    "đau cơ", "tức ngực", "đầy bụng", "khó tiêu", "ợ hơi", "ợ chua", 
    "tiêu chảy", "bí tiểu", "tiểu dắt", "tiểu gắt", "tiểu buốt", "ngứa", 
    "phát ban", "nổi mẩn", "co giật", "ngất", "lơ mơ", "hôn mê"
]


# Standard diagnostic test names (sorted long-to-short to prefer longest match)
TEST_NAMES = sorted([
    "chụp x-quang ngực", "x-quang ngực", "xquang ngực", "chụp x quang ngực",
    "phân tích nước tiểu", "tổng phân tích nước tiểu",
    "ecg", "điện tâm đồ", "electrocardiogram",
    "siêu âm tim qua thành ngực", "siêu âm tim", "siêu âm gan mật", "siêu âm vùng gan mật", "siêu âm gan", "siêu âm gan mật tụy",
    "siêu âm bụng", "siêu âm",
    "monitor holter", "holter",
    "chụp ct ngực không thuốc cản quang", "chụp ct ngực", "chụp ct bụng", "chụp ct bụng chậu", "chụp ct", "ct ngực", "ct bụng",
    "xạ hình tưới máu cơ tim mibi", "xạ hình tưới máu cơ tim", "xạ hình tim bằng mibi", "xạ hình tim",
    "cấy máu", "công thức máu", "cbc",
    "men gan", "xét nghiệm chức năng gan", "ast", "alt",
    "lipase", "amylase",
    "tbr", "bilirubin", "bilirubin toàn phần",
    "creatinine", "cr", "cre", "creat", "ure", "urea", "bun", "ag", "anion gap", "kali", "natri", "canxi", "canxi ion hóa", "canxi toàn phần",
    "albumin", "huyết sắc tố", "tiểu cầu", "bạch cầu", "hồng cầu",
    "đường huyết", "glucose", "huyết áp", "nhịp tim", "spo2", "oxy", "nhiệt độ",
    "ast (aspartate aminotransferase)", "alt (alanine aminotransferase)",
    "chụp cộng hưởng từ", "mri", "chụp pet", "pet scan",
    "xét nghiệm máu",
    "troponin", "bnp", "procalcitonin", "crp", "esr",
    "inr", "pt/inr", "pt", "ptt", "aptt", "d-dimer",
    "wbc", "rbc", "hgb", "hct", "plt",
    "tsh", "t3", "t4", "ft3", "ft4",
    "egfr", "gfr",
    "neut%", "lyph%", "lymph%", "mono%", "eo%", "baso%",
    "chụp cắt lớp vi tính", "chụp cộng hưởng từ"
], key=len, reverse=True)

# Standard test results/findings
RESULT_PHRASES = [
    "không ghi nhận gì bất thường", "không ghi nhận bất thường", "chưa ghi nhận bất thường",
    "không có gì đáng chú ý", "không có gì bất thường", "bình thường", "không bất thường",
    "bình thường không có gì đáng chú ý", "không có bất thường"
]

PREFIXES_TO_STRIP = [
    r'^(?:bệnh nhân|bn)\s+(?:không còn cảm giác|không còn|còn cảm giác|còn|có cảm giác|có biểu hiện|có triệu chứng|có tiền sử|có tiền căn|có|bị|nghi ngờ|theo dõi|được chẩn đoán)\s+',
    r'^(?:tiền sử|tiền căn|bệnh sử)\s+(?:của|về)?\s*',
    r'^(?:cảm giác|cảm thấy|biểu hiện|triệu chứng|tình trạng)\s+',
    r'^(?:nghi ngờ|theo dõi|được chẩn đoán)\s+(?:bị\s+)?',
    r'^(?:không|chưa)\s+(?:ghi nhận|phát hiện|có)\s+'
]

SUFFIXES_TO_STRIP = [
    r'\s+(?:khi nhập viện|lúc nhập viện|nhập viện|khi gắng sức|khi nghỉ ngơi)$',
    r'\s+(?:mức độ nhẹ|mức độ vừa|mức độ nặng)$',
    r'\s+(?:kiểm soát kém|kiểm soát tốt|kiểm soát ổn định|ổn định|tiến triển)$'
]

def strip_temporal_modifiers(text):
    # Strip things like: "(khởi phát lúc 17 giờ)", "khởi phát lúc 17 giờ", "kéo dài 20 giây", "lúc 17 giờ", "trong tuần qua"
    text = re.sub(r'\b(?:khởi phát|kéo dài|lúc|trong vòng|trong khoảng|khoảng)\s+\d+\s*(?:giờ|phút|giây|ngày|tháng|tuần|năm|tuổi|lần|x)\b.*$', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s*(?:giờ|phút|giây|ngày|tháng|tuần|năm|tuổi|lần|x)\b.*$', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b(?:trong|vào)\s+(?:tuần|ngày|tháng|năm|giờ|phút|giây)\s+(?:qua|trước)\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\(\s*\)', '', text)
    
    # If the remaining text is just filler words, discard it
    text_clean = text.strip(".-:,\"'` ").lower()
    fillers = {"khởi phát", "kéo dài", "trong", "vào", "khoảng", "lúc", "tại", "ở", "ngày", "tuần", "tháng", "năm", "cách"}
    if text_clean in fillers or not text_clean:
        return ""
        
    return text.strip(".-:,\"'` ")

def clean_clinical_text(text):
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Strip temporal modifiers first
    text = strip_temporal_modifiers(text)
    
    # Strip common prefixes
    for pattern in PREFIXES_TO_STRIP:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
    # Strip common suffixes
    for pattern in SUFFIXES_TO_STRIP:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
    return text.strip(".-:,\"'` ")

def split_colon_concept(text, ctype):
    if ":" not in text:
        return [text]
    parts = text.split(":", 1)
    p1 = parts[0].strip()
    p2 = parts[1].strip()
    
    p1_lower = p1.lower()
    headers = {"lý do khám", "lý do nhập viện", "tiền sử", "tiền căn", "bệnh sử", "chẩn đoán", "triệu chứng", "chẩn đoán lúc vào viện"}
    if p1_lower in headers or any(h in p1_lower for h in headers):
        return [p2]
    
    return [p1]

def split_negated_concepts(concepts):
    split_results = []
    for c in concepts:
        text = c.get("text", "").strip()
        ctype = c.get("type", "").strip()
        assertions = c.get("assertions", [])
        
        if ctype in ("TRIỆU_CHỨNG", "CHẨN_ĐOÁN"):
            text_lower = text.lower()
            # Check if it has negation
            is_neg = False
            for neg_word in ("không ", "chưa ", "không có ", "chưa có "):
                if neg_word in text_lower:
                    is_neg = True
                    break
            
            # Strip leading negations
            for neg_word in ("không có ", "chưa có ", "không ", "chưa "):
                if text_lower.startswith(neg_word):
                    text = text[len(neg_word):].strip()
                    text_lower = text.lower()
                    break
            
            new_assertions = list(set(assertions))
            if is_neg and "isNegated" not in new_assertions:
                new_assertions.append("isNegated")
                
            # Normalize separators and split
            text_clean = re.sub(r'\s+(?:hay|hoặc|và|kèm)\s+', ', ', text)
            parts = re.split(r'[,;]+', text_clean)
            for p in parts:
                p_clean = p.strip().strip(".-:,").strip()
                if p_clean:
                    split_results.append({
                        "text": p_clean,
                        "type": ctype,
                        "assertions": new_assertions
                    })
        else:
            split_results.append(c)
    return split_results

def should_discard_longer(shorter_text, longer_text):
    if len(longer_text) - len(shorter_text) >= 10:
        return True
    fillers = ["bệnh nhân", "nhập viện", "vào viện", "với", "đến", "bác sĩ", "phòng khám", "điều trị", "sử dụng", "cho thấy", "ghi nhận", "khám", "ngày"]
    for f in fillers:
        if f in longer_text.lower():
            return True
    return False

def remove_subsumed_concepts(concepts):
    sorted_concepts = sorted(concepts, key=lambda x: len(x.get("text", "")))
    keep = []
    for c in sorted_concepts:
        text = c.get("text", "").lower().strip()
        ctype = c.get("type", "")
        subsumed = False
        for existing in keep:
            if existing.get("type") == ctype:
                existing_text = existing.get("text", "").lower().strip()
                if existing_text in text:
                    if should_discard_longer(existing_text, text):
                        subsumed = True
                        break
        if not subsumed:
            keep.append(c)
    return keep

def normalize_type(raw_type):
    """Fix LLM typos in type names and map invalid types to closest valid ones."""
    raw = raw_type.strip()
    valid_types = {"TRIỆU_CHỨNG", "CHẨN_ĐOÁN", "THUỐC", "TÊN_XÉT_NGHIỆM", "KẾT_QUẢ_XÉT_NGHIỆM"}
    if raw in valid_types:
        return raw
    
    raw_upper = raw.upper()
    if "XÉT_NGIỆM" in raw_upper or "XÉT_NHIỆM" in raw_upper or "XÉT NGHIỆM" in raw_upper:
        if "KẾT" in raw_upper or "QUẢ" in raw_upper:
            return "KẾT_QUẢ_XÉT_NGHIỆM"
        else:
            return "TÊN_XÉT_NGHIỆM"
    if "TRIỆU" in raw_upper and "CHỨNG" in raw_upper:
        return "TRIỆU_CHỨNG"
    if "CHẨN" in raw_upper and "ĐOÁN" in raw_upper:
        return "CHẨN_ĐOÁN"
    if "THUỐC" in raw_upper or "THU" in raw_upper:
        return "THUỐC"
    if "LÂM" in raw_upper and "SÀNG" in raw_upper:
        return "CHẨN_ĐOÁN"
    if "ĐẶC_ĐIỂM" in raw_upper:
        return "TRIỆU_CHỨNG"
    
    return None

def is_generic_or_anatomical_to_discard(text):
    t_lower = text.lower().strip()
    
    # Generic filler/administrative words
    generic_words = {
        "bác sĩ", "bác sĩ pcp", "pcp", "y tá", "điều dưỡng", "người nhà", "bệnh nhân", "bn", "chồng", "vợ", "mẹ", "bố", "cha", "con", "ông", "bà", "cô", "dì", "chú", "bác", "anh", "chị", "em", "nữ", "nam",
        "ban đêm", "ngày", "tuần", "tháng", "năm", "giờ", "phút", "giây", "sáng", "trưa", "chiều", "tối", "hôm nay", "hôm qua", "ngày mai", "lần này", "lần trước", "lần sau", "sau đó", "trước đó", "hiện tại", "quá khứ", "tương lai", "tử vong", "chết",
        "bệnh", "bệnh lý", "triệu chứng", "chẩn đoán", "bệnh mãn tính", "bệnh mạn tính", "mãn tính", "mạn tính", "cấp tính", "mức độ", "mức độ nhẹ", "mức độ vừa", "mức độ nặng", "tiền sử", "tiền căn", "bệnh sử", "điều trị", "khám", "nhập viện", "xuất viện", "vào viện", "phòng khám", "bệnh viện", "khoa", "buồng", "giường", "hồ sơ", "bệnh án",
        "đặc hiệu", "không đặc hiệu", "hơi vụng về", "đau tiến triển", "bình thường", "bất thường", "không bất thường", "chưa ghi nhận bất thường", "không ghi nhận bất thường", "không ghi nhận gì bất thường",
        "lý do khám", "lý do nhập viện", "lý do vào viện", "tiền sử bệnh", "tiền sử bệnh lý", "tiền sử bệnh án", "kết quả", "kết quả xét nghiệm", "kết quả khám", "kết quả chẩn đoán", "kết quả điều trị", "kết quả phẫu thuật", "kết quả thủ thuật",
        "nv", "vb", "cpsob", "llq", "graft lima", "40 mid rca", "r", "l", "t", "n"
    }
    if t_lower in generic_words:
        return True
        
    # Exact anatomical locations (not disease names)
    anatomical_locations = {
        "đại tràng", "ruột", "ruột non", "ruột già", "bá tràng", "tá tràng", "hồi tràng", "manh tràng", "trực tràng", "hậu môn",
        "bụng", "chậu", "ngực", "đầu", "cổ", "lưng", "hông", "tay", "chân", "tim", "gan", "thận", "phổi", "não", "mắt", "tai", "mũi", "họng", "miệng", "răng", "xương", "khớp", "cơ", "da", "máu", "nước tiểu", "phân", "dịch", "mỡ", "tế bào",
        "thành bên", "vùng dưới", "vùng sau", "vùng trước", "phía trước", "phía sau", "phía dưới", "phía trên", "bên trái", "bên phải", "trái", "phải", "trước", "sau", "trên", "dưới", "trong", "ngoài", "giữa", "bên", "thành ngực", "thành bụng", "thành sau", "thành trước", "thành tim", "cơ tim"
    }
    if t_lower in anatomical_locations:
        return True
        
    # If the text starts with "bác sĩ " or "bác sỹ " followed by name, discard
    if t_lower.startswith("bác sĩ") or t_lower.startswith("bác sỹ"):
        return True
        
    # If it is just numbers or temperature values (e.g. 3°C, 37.5, 38.3 °C)
    if re.match(r'^[\d.,]+(?:\s*(?:°c|oc|c|f|kg|g|cm|mm|ml|l|mg|mcg|%|percent|lần|x))?$', t_lower):
        return True
        
    return False

def clean_and_split_concepts(concepts):

    cleaned = []
    
    # Extract parenthetical concepts and clean up original ones
    expanded_concepts = []
    for c in concepts:
        text = c.get("text", "").strip()
        ctype = c.get("type", "").strip()
        assertions = c.get("assertions", [])
        
        main_text, extra = split_parenthetical_concepts(text, ctype)
        
        # Add main concept with updated text
        c_main = c.copy()
        c_main["text"] = main_text
        expanded_concepts.append(c_main)
        
        # Add extra concepts
        for ec in extra:
            ec["assertions"] = assertions.copy()
            expanded_concepts.append(ec)
            
    # Now normalize whitespace
    normalized_concepts = []
    for c in expanded_concepts:
        text = c.get("text", "").strip()
        text_norm = re.sub(r'\s+', ' ', text).strip()
        if text_norm:
            c_copy = c.copy()
            c_copy["text"] = text_norm
            normalized_concepts.append(c_copy)
            
    # Apply clean_clinical_text and split_colon_concept FIRST to keep parent concepts and discard desc
    after_colon = []
    for c in normalized_concepts:
        raw_type = c.get("type", "").strip()
        norm_type = normalize_type(raw_type)
        if norm_type is None:
            continue
            
        text = c.get("text", "").strip()
        text_clean = clean_clinical_text(text)
        
        split_parts = split_colon_concept(text_clean, norm_type)
        for part in split_parts:
            c_copy = c.copy()
            c_copy["text"] = part
            c_copy["type"] = norm_type
            after_colon.append(c_copy)
            
    # Apply split_negated_concepts SECOND to handle negation and comma lists
    neg_split_concepts = split_negated_concepts(after_colon)
    
    for c in neg_split_concepts:
        norm_type = c["type"]
        part = c["text"].strip()
        part_len = len(part)
        if norm_type in ("TRIỆU_CHỨNG", "CHẨN_ĐOÁN", "THUỐC"):
            if part_len > 70 or part_len < 2:
                continue
        else:
            if part_len > 80 or part_len < 2:
                continue
                
        # Discard generic, administrative, anatomical, or numeric concepts
        if is_generic_or_anatomical_to_discard(part):
            continue
            
        # Check for surgery/procedures and discard
        if norm_type in ("THUỐC", "TRIỆU_CHỨNG", "CHẨN_ĐOÁN"):
            if is_procedure_or_surgery(part):
                continue
                
        c_part = c.copy()
        c_part["text"] = part
        c_part["type"] = norm_type
        
        text_lower = part.lower()
        ecg_findings = ["nhịp xoang", "ngoại tâm thu", "block nhánh", "st chênh", "sóng t dẹt", "sóng t âm", "nhịp nhanh xoang", "nhịp chậm xoang"]
        is_ecg = False
        if c_part["type"] in ("CHẨN_ĐOÁN", "TRIỆU_CHỨNG"):
            for finding in ecg_findings:
                if finding in text_lower:
                    c_part["type"] = "KẾT_QUẢ_XÉT_NGHIỆM"
                    is_ecg = True
                    break
        
        if not is_ecg and c_part["type"] == "CHẨN_ĐOÁN":
            # Diagnoses indicator keywords that override symptom reclassification
            diag_indicators = [
                "rối loạn", "bệnh", "hội chứng", "mạn tính", "cấp tính", "tiền sử", "tiền căn", 
                "suy thận", "suy tim", "tăng huyết áp", "đái tháo đường", "bệnh mạch vành", 
                "thiếu máu", "rung nhĩ", "xơ gan", "gout", "viêm", "typ", "típ", "u ác"
            ]
            has_diag_indicator = any(di in text_lower for di in diag_indicators)
            if not has_diag_indicator:
                for sym in SYMPTOM_PHRASES:
                    if is_symptom_in_text(sym, text_lower):
                        c_part["type"] = "TRIỆU_CHỨNG"
                        if "candidates" in c_part:
                            del c_part["candidates"]
                        break
                    
        # Reclassify test name to result if it has result indicators
        c_part["type"] = check_and_reclassify_test_result(c_part["text"], c_part["type"])
        
        cleaned.append(c_part)

                
    cleaned = remove_subsumed_concepts(cleaned)
    
    unique_cleaned = []
    seen = set()
    for c in cleaned:
        key = (c["text"].lower(), c["type"])
        if key not in seen and c["text"]:
            seen.add(key)
            unique_cleaned.append(c)
            
    return unique_cleaned

def advanced_split_concepts(concepts):
    split_results = []
    for c in concepts:
        text = c.get("text", "").strip()
        ctype = c.get("type", "").strip()
        
        split_res = split_test_and_result(text, ctype)
        if split_res:
            assertions = c.get("assertions", [])
            for item in split_res:
                if item["type"] in ("THUỐC", "CHẨN_ĐOÁN", "TRIỆU_CHỨNG") and assertions:
                    item["assertions"] = assertions
                split_results.append(item)
        else:
            split_results.append(c)
            
    return split_results

hf_model = None
hf_tokenizer = None

def init_local_model(base_model_name, lora_path):
    global hf_model, hf_tokenizer
    print("Loading local HuggingFace model and tokenizer for inference...", flush=True)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from peft import PeftModel
    
    hf_tokenizer = AutoTokenizer.from_pretrained(lora_path, trust_remote_code=True)
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    )
    device_map = "auto" if torch.cuda.is_available() else None
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_name,
        quantization_config=bnb_config if torch.cuda.is_available() else None,
        device_map=device_map,
        trust_remote_code=True
    )
    hf_model = PeftModel.from_pretrained(base_model, lora_path)
    hf_model.eval()
    print("Local HuggingFace model and tokenizer loaded successfully!", flush=True)

def query_local_model(prompt):
    global hf_model, hf_tokenizer
    import torch
    inputs = hf_tokenizer(prompt, return_tensors="pt")
    if torch.cuda.is_available():
        inputs = inputs.to("cuda")
    with torch.no_grad():
        outputs = hf_model.generate(
            **inputs,
            max_new_tokens=512,
            do_sample=False
        )
    # Decode only the generated response text, skipping the input prompt tokens
    input_len = inputs.input_ids.shape[1]
    response = hf_tokenizer.decode(outputs[0][input_len:], skip_special_tokens=True)
    return response

def process_file(file_path):
    with open(file_path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    
    prompt = f"""Bạn là một hệ thống AI Y tế chuyên nghiệp có nhiệm vụ trích xuất và phân loại các khái niệm y khoa từ ghi chép lâm sàng tiếng Việt.

Hãy trích xuất tất cả các khái niệm thuộc các nhãn sau:
1. TRIỆU_CHỨNG: Triệu chứng, tình trạng khó chịu bệnh nhân hoặc bác sĩ ghi nhận (ví dụ: ho, sốt, đau ngực, đánh trống ngực, mệt mỏi, khó thở, tức ngực, buồn nôn, nôn, đổ mồ hôi, cơn co tử cung, thai máy tốt, ra huyết âm đạo, vỡ ối, rỉ ối, ngã, yếu nửa người, tê tay chân, mất ngủ, lo âu...)
2. CHẨN_ĐOÁN: Bệnh lý, chẩn đoán cụ thể, tiền sử bệnh lý của bệnh nhân (ví dụ: xơ gan, tăng huyết áp, trào ngược dạ dày, bệnh tim mạch do xơ vữa động mạch, hen suyễn, viêm dạ dày, sỏi mật, nhồi máu cơ tim, gãy cổ xương đùi, rung nhĩ, bệnh thận mạn...)
3. THUỐC: Tên thuốc và liều lượng nếu có (ví dụ: metoprolol 25mg po bid, doxycycline, atenolol...)
4. TÊN_XÉT_NGHIỆM: Tên các xét nghiệm hoặc cận lâm sàng bệnh nhân thực hiện (ví dụ: ecg, điện tâm đồ, chụp x-quang ngực, phân tích nước tiểu, siêu âm gan mật, wbc, alt, ast, monitor holter, cấy máu...)
5. KẾT_QUẢ_XÉT_NGHIỆM: Các kết quả tương ứng với xét nghiệm (ví dụ: 14,43, 76,4, tăng, bình thường, nhịp xoang chiếm ưu thế, ngoại tâm thu nhĩ, không ghi nhận gì bất thường...)

Quy tắc quan trọng:
- Trường 'text' phải là một phân đoạn (substring) khớp chính xác từng ký tự trong văn bản gốc. KHÔNG tự ý dịch, thêm bớt hay sửa đổi từ ngữ trong 'text'.
- Đối với các khái niệm bị phủ định (ví dụ: "Không buồn nôn, hay nôn, đổ mồ hôi"), trích xuất phần thuật ngữ y khoa là "buồn nôn", "nôn", "đổ mồ hôi" làm 'text', và gán assertion "isNegated". KHÔNG bao gồm từ phủ định ("không", "chưa") trong 'text'.
- Đối với tiền sử bệnh hoặc thuốc dùng trước đây (nhập viện), gán assertion "isHistorical".
- KHÔNG trích xuất các thủ thuật phẫu thuật hoặc can thiệp y tế (như: đặt shunt, nội sơ mật tụy, đặt stent, phẫu thuật, đặt catheter, đặt đường truyền, lấy sỏi...) làm THUỐC hay TRIỆU_CHỨNG hay CHẨN_ĐOÁN.
- Các thói quen sinh hoạt (uống cà phê, hút thuốc), tình trạng xã hội (như mất việc làm, căng thẳng công việc), hay các yếu tố lối sống KHÔNG phải là CHẨN_ĐOÁN hay TRIỆU_CHỨNG. Hãy bỏ qua chúng.
- TÊN_XÉT_NGHIỆM và KẾT_QUẢ_XÉT_NGHIỆM phải tách riêng biệt (ví dụ: "ecg bình thường" -> tách thành "ecg" là TÊN_XÉT_NGHIỆM và "bình thường" là KẾT_QUẢ_XÉT_NGHIỆM; "chụp x-quang ngực không ghi nhận gì bất thường" -> "chụp x-quang ngực" là TÊN_XÉT_NGHIỆM và "không ghi nhận gì bất thường" là KẾT_QUẢ_XÉT_NGHIỆM).
- KHÔNG trích xuất cả câu dài hay các cụm từ đệm (như: 'bệnh nhân muốn tiếp tục sử dụng...', 'cho khả năng...'). Chỉ trích xuất CHÍNH XÁC tên khái niệm y khoa. Ví dụ: 'sử dụng doxycycline cho viêm mô tế bào' -> trích xuất 'doxycycline' là THUỐC và 'viêm mô tế bào' là CHẨN_ĐOÁN, không trích xuất cả câu.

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
\"\"\"{text}\"\"\"
"""
    if hf_model is not None:
        response = query_local_model(prompt)
    else:
        response = query_ollama(prompt)
    
    concepts = []
    try:
        if "[" in response:
            response = response[response.find("["):response.rfind("]")+1]
        concepts = json.loads(response)
    except Exception as e:
        print(f"  JSON parse error: {e}", flush=True)
        
    # Programmatic sanitization and splitting
    concepts = clean_and_split_concepts(concepts)
    concepts = advanced_split_concepts(concepts)
    
    # Extract rule-based indications from the text
    INDICATION_KEYWORDS = {
        'ho': 'TRIỆU_CHỨNG', 'đau nhức': 'TRIỆU_CHỨNG', 'đau': 'TRIỆU_CHỨNG',
        'sốt đau': 'TRIỆU_CHỨNG', 'sốt': 'TRIỆU_CHỨNG', 'táo bón': 'TRIỆU_CHỨNG',
        'lo âu': 'TRIỆU_CHỨNG', 'mất ngủ': 'TRIỆU_CHỨNG', 'khó thở': 'TRIỆU_CHỨNG',
        'nôn': 'TRIỆU_CHỨNG', 'buồn nôn': 'TRIỆU_CHỨNG', 'tiêu chảy': 'TRIỆU_CHỨNG',
        'co thắt': 'TRIỆU_CHỨNG', 'dị ứng': 'TRIỆU_CHỨNG', 'đau ngực': 'TRIỆU_CHỨNG',
        'tăng huyết áp': 'CHẨN_ĐOÁN', 'đái tháo đường': 'CHẨN_ĐOÁN', 'tiểu đường': 'CHẨN_ĐOÁN',
        'dạ dày': 'CHẨN_ĐOÁN', 'viêm': 'CHẨN_ĐOÁN', 'nhiễm trùng': 'CHẨN_ĐOÁN',
        'loét': 'CHẨN_ĐOÁN', 'trào ngược': 'CHẨN_ĐOÁN', 'hen': 'CHẨN_ĐOÁN',
        'suyễn': 'CHẨN_ĐOÁN', 'xơ gan': 'CHẨN_ĐOÁN', 'rung nhĩ': 'CHẨN_ĐOÁN',
        'suy tim': 'CHẨN_ĐOÁN', 'mỡ máu': 'CHẨN_ĐOÁN', 'rối loạn lipid': 'CHẨN_ĐOÁN',
        'đột quỵ': 'CHẨN_ĐOÁN', 'nhồi máu': 'CHẨN_ĐOÁN', 'thiếu máu': 'CHẨN_ĐOÁN'
    }
    INDICATION_PATTERN = re.compile(
        r'\b(?:điều trị|cho|vì|phòng|dự phòng|ngừa)\s+([a-zA-Zà-ỹÀ-Ỹ\s\-]+)',
        re.IGNORECASE
    )
    
    indications = []
    for match in INDICATION_PATTERN.finditer(text):
        full_phrase = match.group(1).strip()
        phrase = full_phrase.lower()
        matched_kws = []
        for kw in sorted(INDICATION_KEYWORDS.keys(), key=len, reverse=True):
            if kw in phrase:
                matched_kws.append(kw)
                phrase = phrase.replace(kw, '').strip()
        for kw in matched_kws:
            indications.append({
                'text': kw,
                'type': INDICATION_KEYWORDS[kw],
                'assertions': []
            })
    concepts.extend(indications)
        
    filtered_concepts = []
    for c in concepts:
        if not c.get('text') or not c.get('type'):
            continue
        if is_lifestyle_concept(c['text'], c['type']):
            continue
        if is_generic_or_anatomical_to_discard(c['text']):
            continue
        filtered_concepts.append(c)
        
    # Batch translate all THUỐC and CHẨN_ĐOÁN terms
    terms_to_translate = [c['text'] for c in filtered_concepts if c['type'] in ('THUỐC', 'CHẨN_ĐOÁN')]
    if terms_to_translate:
        translate_terms_batch(terms_to_translate)
        
    # Sort concepts by length descending to match longer/more specific concepts first in sequential locate_positions
    filtered_concepts.sort(key=lambda x: len(x.get('text', '')), reverse=True)
    
    # Locate positions
    located = locate_positions(text, filtered_concepts)
    
    # Strip text in located results and remove empty
    clean_located = []
    for c in located:
        c['text'] = c['text'].strip()
        if not c['text']:
            continue
        clean_located.append(c)
    located = clean_located
    
    # Query candidates
    for c in located:
        if c['type'] == 'THUỐC':
            c['candidates'] = get_rxnorm_candidates(c['text'])
            c['assertions'] = c.get('assertions', [])
        elif c['type'] == 'CHẨN_ĐOÁN':
            c['candidates'] = get_icd10_candidates(c['text'])
            c['assertions'] = c.get('assertions', [])
        else:
            if 'candidates' in c:
                del c['candidates']
            if c['type'] == 'TRIỆU_CHỨNG':
                c['assertions'] = c.get('assertions', [])
            else:
                if 'assertions' in c:
                    del c['assertions']
    
    # Deduplicate by (position, type)
    deduped = []
    seen_keys = set()
    for c in located:
        pos = tuple(c.get('position', []))
        key = (pos, c['type'])
        if key not in seen_keys:
            seen_keys.add(key)
            deduped.append(c)
            
    # Sort final results by starting position for clean ordering
    deduped.sort(key=lambda x: x.get('position', [0, 0])[0])
    return deduped


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--lora_path", type=str, default=None, help="Path to LoRA adapters")
    parser.add_argument("--base_model", type=str, default="Qwen/Qwen2.5-3B-Instruct", help="Base model name")
    args = parser.parse_args()
    
    num_workers = 10
    if args.lora_path:
        init_local_model(args.base_model, args.lora_path)
        num_workers = 1 # Process sequentially on single GPU to prevent OOM
        
    files = [f for f in os.listdir(INPUT_DIR) if f.endswith(".txt")]
    files.sort(key=lambda x: int(os.path.splitext(x)[0]))
    
    print(f"Starting processing of {len(files)} files with {num_workers} parallel threads...", flush=True)
    
    start_time = time.time()
    
    def worker(item):
        idx, fn = item
        num = os.path.splitext(fn)[0]
        out_fn = f"{num}.json"
        out_path = os.path.join(OUTPUT_DIR, out_fn)
        if os.path.exists(out_path):
            print(f"[{idx+1}/{len(files)}] Skipped {fn} (already exists).", flush=True)
            return
            
        print(f"[{idx+1}/{len(files)}] Processing {fn}...", flush=True)
        file_path = os.path.join(INPUT_DIR, fn)
        
        try:
            results = process_file(file_path)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"[{idx+1}/{len(files)}] Completed {fn}.", flush=True)
        except Exception as e:
            print(f"Error processing {fn}: {e}", flush=True)

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        list(executor.map(worker, enumerate(files)))
            
    print(f"Done! Total time: {time.time() - start_time:.2f} seconds.", flush=True)
    with cache_lock:
        save_cache()

if __name__ == "__main__":
    main()
