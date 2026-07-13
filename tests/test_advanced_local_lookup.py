import sqlite3
import re

def clean_drug_words(term):
    # Lowercase
    t = term.lower().strip()
    # Replace punctuation with spaces
    t = re.sub(r'[-:–,;|\/\\()]', ' ', t)
    words = t.split()
    
    stop_words = {
        'po', 'iv', 'im', 'sc', 'pr', 'sl', 'bid', 'tid', 'qid', 'qd', 'daily', 'prn', 
        'qhs', 'qam', 'xl', 'xr', 'la', 'cr', 'sr', 'x', 'q6h', 'q12h', 'q24h', 'qd',
        'q6h:prn', 'qid:prn', 'bid:prn', 'daily:prn', 'qhs:prn', 'qam:prn'
    }
    
    cleaned = []
    for w in words:
        w_clean = w.strip(".:,;()[]-")
        if w_clean and w_clean not in stop_words:
            cleaned.append(w_clean)
    return cleaned

def local_get_rxnorm_candidates(drug_name):
    # 1. Clean words
    words = clean_drug_words(drug_name)
    if not words:
        return []
        
    has_dosage = any(bool(re.search(r'\d', w)) for w in words)
    
    conn = sqlite3.connect("RxNorm_Data/rxnorm_crawled.db")
    cursor = conn.cursor()
    
    # 2. Set target TTYs
    if has_dosage:
        target_ttys = ('SCD', 'SBD')
    else:
        target_ttys = ('IN', 'BN', 'MIN', 'PIN')
        
    # Build query
    # Find all concepts that contain all of the cleaned words
    where_clauses = ["LOWER(name) LIKE ?"] * len(words)
    q_str = f"SELECT rxcui, name, tty FROM concepts WHERE ({' AND '.join(where_clauses)}) AND tty IN {target_ttys}"
    params = [f"%{w}%" for w in words]
    
    try:
        cursor.execute(q_str, params)
        matches = cursor.fetchall()
    except Exception as e:
        print("SQL Error:", e)
        matches = []
        
    # If no matches with SCD/SBD, fall back to SCDC/DF/SBDF
    if not matches and has_dosage:
        target_ttys_fallback = ('SCDC', 'SBDF', 'DF')
        q_str = f"SELECT rxcui, name, tty FROM concepts WHERE ({' AND '.join(where_clauses)}) AND tty IN {target_ttys_fallback}"
        try:
            cursor.execute(q_str, params)
            matches = cursor.fetchall()
        except Exception:
            pass
            
    # If still no matches, fall back to IN/BN/MIN/PIN
    if not matches:
        target_ttys_fallback = ('IN', 'BN', 'MIN', 'PIN')
        q_str = f"SELECT rxcui, name, tty FROM concepts WHERE ({' AND '.join(where_clauses)}) AND tty IN {target_ttys_fallback}"
        try:
            cursor.execute(q_str, params)
            matches = cursor.fetchall()
        except Exception:
            pass
            
    conn.close()
    
    # Prioritize:
    # 1. SCD over SBD
    # 2. Tablet over Capsule
    if matches:
        # Sort or prioritize
        # Let's filter SCD first
        scds = [m for m in matches if m[2] == 'SCD']
        if scds:
            tablets = [m for m in scds if 'tablet' in m[1].lower()]
            if tablets:
                return [tablets[0][0]]
            return [scds[0][0]]
        # Brand name fallback
        sbds = [m for m in matches if m[2] == 'SBD']
        if sbds:
            return [sbds[0][0]]
        # Generic ingredient fallback
        ins = [m for m in matches if m[2] == 'IN']
        if ins:
            return [ins[0][0]]
        return [matches[0][0]]
        
    return []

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
    cands = local_get_rxnorm_candidates(d)
    print(f"Drug: {repr(d)} -> Cleaned: {clean_drug_words(d)} -> Local Candidate: {cands}")
