import sqlite3
import re

def extract_base_name(text):
    # Strip dosage, route, frequency
    parts = re.split(r'\s+\d', text, maxsplit=1)
    name = parts[0].strip()
    name = re.split(r'\s+(?:po|iv|im|sc|pr|sl|bid|tid|qid|qd|daily|prn|qhs|qam|q\d|suspension|solution|tablet|capsule|oral|cream|ointment|gel)', name, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    name = name.strip(".:,;()[]-")
    return name

def score_concept(concept_name, tty, full_text_lower, base_words):
    concept_lower = concept_name.lower()
    
    # 1. Base mismatch penalty
    # The concept name MUST contain all base words
    for bw in base_words:
        if bw not in concept_lower:
            return -1000  # Discard
            
    score = 0
    
    # 2. TTY priority
    if tty == 'SCD':
        score += 15
    elif tty == 'SBD':
        score += 10
    elif tty == 'SCDC':
        score += 5
    elif tty == 'IN':
        score += 2
        
    # 3. Match dosage/strength
    full_numbers = re.findall(r'\b\d+(?:\.\d+)?\b', full_text_lower)
    matched_numbers = 0
    for num in full_numbers:
        # Check if the number appears as a distinct number in the concept name
        # E.g. "10" matches "10 MG" but not "100 MG"
        if re.search(r'\b' + re.escape(num) + r'\b', concept_lower):
            score += 12
            matched_numbers += 1
            
    # 4. Form match
    forms = ['tablet', 'capsule', 'suspension', 'solution', 'injection', 'cream', 'ointment', 'gel', 'inhaler', 'puff']
    for f in forms:
        if f in full_text_lower and f in concept_lower:
            score += 8
            
    # Standard form preference (oral tablet, oral capsule)
    if 'oral tablet' in concept_lower and 'tablet' in full_text_lower:
        score += 2
    if 'oral capsule' in concept_lower and 'capsule' in full_text_lower:
        score += 2
    # If no form is specified in text, still prefer standard 'oral tablet' or 'oral capsule'
    if not any(f in full_text_lower for f in forms):
        if 'oral tablet' in concept_lower or 'oral capsule' in concept_lower:
            score += 2
            
    # 5. Length/Extra words penalty
    extra_words = len(concept_lower.split()) - len(base_words)
    score -= extra_words * 0.5
    
    # 6. multi-ingredient penalty (check with spaces " / " to avoid concentration slashes "MG/ML")
    if ' / ' in concept_lower and ' / ' not in full_text_lower:
        score -= 25
        
    return score

def resolve_cui_local(drug_name, translation_cache=None):
    if translation_cache and drug_name in translation_cache:
        eng_name = translation_cache[drug_name]
    else:
        eng_name = drug_name
        
    base_eng = extract_base_name(eng_name)
    # Remove strength units and form words from base words
    discard_words = {'and', 'with', 'or', 'for', 'xl', 'xr', 'la', 'cr', 'sr', 'ml', 'mg', 'g', 'mcg', 'tablet', 'capsule', 'oral'}
    base_words = [w for w in base_eng.lower().split() if w not in discard_words]
    if not base_words:
        return [], []
        
    conn = sqlite3.connect("RxNorm_Data/rxnorm_crawled.db")
    cursor = conn.cursor()
    
    # Query using base words
    q_str = "SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ?"
    params = [f"%{base_words[0]}%"]
    
    for bw in base_words[1:]:
        q_str += " AND LOWER(name) LIKE ?"
        params.append(f"%{bw}%")
        
    try:
        cursor.execute(q_str, params)
        rows = cursor.fetchall()
    except Exception as e:
        print("SQL Error:", e)
        rows = []
    finally:
        conn.close()
        
    if not rows:
        return [], []
        
    scored_candidates = []
    full_text_lower = eng_name.lower()
    for rxcui, name, tty in rows:
        sc = score_concept(name, tty, full_text_lower, base_words)
        if sc > -500:
            scored_candidates.append((rxcui, name, tty, sc))
            
    scored_candidates.sort(key=lambda x: x[3], reverse=True)
    
    if scored_candidates:
        return [scored_candidates[0][0]], scored_candidates[:3]
    return [], []

# Test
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

for d in sample_drugs:
    cands, top3 = resolve_cui_local(d)
    print(f"\nDrug: {repr(d)}")
    print(f"  Top CUI: {cands}")
    print(f"  Top 3 scored:")
    for c in top3:
        print(f"    CUI: {c[0]}, Name: {c[1]}, TTY: {c[2]}, Score: {c[3]}")
