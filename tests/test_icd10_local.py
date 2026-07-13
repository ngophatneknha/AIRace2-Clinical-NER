import sqlite3
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

def resolve_icd10_local(diagnosis_name, translation_cache=None):
    if translation_cache and diagnosis_name in translation_cache:
        eng_name = translation_cache[diagnosis_name]
    else:
        eng_name = diagnosis_name
        
    # Clean term
    term = eng_name.lower().strip()
    term = re.sub(r'[-:–,;|\/\\()]', ' ', term)
    words = [w for w in term.split() if w not in {'and', 'with', 'or', 'for', 'of', 'to', 'in', 'on', 'at', 'by'}]
    if not words:
        return [], []
        
    conn = sqlite3.connect("ICD10_Data/icd10_crawled.db")
    cursor = conn.cursor()
    
    # 1. Try to find concepts containing all words in the title or matching the code
    # Build query
    where_clauses = []
    params = []
    
    # If the first word looks like an ICD-10 code (letter followed by numbers)
    is_code = bool(re.match(r'^[a-z]\d', words[0], re.IGNORECASE))
    if is_code:
        # Match code exactly
        q_str = "SELECT code, title FROM entities WHERE LOWER(code) = ?"
        params = [words[0].lower()]
    else:
        # Match all words in title
        where_clauses = ["LOWER(title) LIKE ?"] * len(words)
        q_str = f"SELECT code, title FROM entities WHERE {' AND '.join(where_clauses)}"
        params = [f"%{w}%" for w in words]
        
    try:
        cursor.execute(q_str, params)
        rows = cursor.fetchall()
    except Exception as e:
        print("SQL Error:", e)
        rows = []
        
    # 2. Fallback: search using fewer words if no matches
    if not rows and len(words) > 1 and not is_code:
        # Try matching first 2 words
        where_clauses = ["LOWER(title) LIKE ?"] * min(len(words), 2)
        q_str = f"SELECT code, title FROM entities WHERE {' AND '.join(where_clauses)}"
        params = [f"%{w}%" for w in words[:2]]
        try:
            cursor.execute(q_str, params)
            rows = cursor.fetchall()
        except Exception:
            pass
            
    # 3. Second fallback: match any word in title
    if not rows and not is_code:
        # Try matching just the first word
        q_str = "SELECT code, title FROM entities WHERE LOWER(title) LIKE ?"
        params = [f"%{words[0]}%"]
        try:
            cursor.execute(q_str, params)
            rows = cursor.fetchall()
        except Exception:
            pass
            
    conn.close()
    
    # Sort results by match score
    # Score based on how short the title is (conciseness)
    scored = []
    for code, title in rows:
        if not code:  # Skip empty codes
            continue
        title_lower = title.lower()
        # Count extra words
        extra_words = len(title_lower.split()) - len(words)
        score = -extra_words
        scored.append((code, title, score))
        
    scored.sort(key=lambda x: x[2], reverse=True)
    
    if scored:
        return [scored[0][0]], scored[:5]
    return [], []

# Test with some diagnoses
sample_diagnoses = [
    "hypertension",
    "đái tháo đường typ 2",  # type 2 diabetes
    "viêm phế quản cấp",  # acute bronchitis
    "suy tim",  # heart failure
    "nhồi máu cơ tim"  # myocardial infarction
]

translations = {
    "đái tháo đường typ 2": "type 2 diabetes",
    "viêm phế quản cấp": "acute bronchitis",
    "suy tim": "heart failure",
    "nhồi máu cơ tim": "myocardial infarction"
}

for diag in sample_diagnoses:
    trans = translations.get(diag, diag)
    res, top5 = resolve_icd10_local(diag, {diag: trans})
    print(f"\nDiagnosis: {repr(diag)} ({trans})")
    print(f"  Top Code: {res}")
    print(f"  Top scored:")
    for r in top5[:3]:
        print(f"    Code: {r[0]}, Title: {r[1]}, Score: {r[2]}")
