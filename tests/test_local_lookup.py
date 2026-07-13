import sqlite3

def test_query(term, is_dose_term):
    print(f"\nQuerying: {term} (is_dose={is_dose_term})")
    conn = sqlite3.connect("RxNorm_Data/rxnorm_crawled.db")
    cursor = conn.cursor()
    
    # Try exact match (case-insensitive)
    cursor.execute("SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) = ?", (term.lower(),))
    exact_matches = cursor.fetchall()
    print(f"Exact matches count: {len(exact_matches)}")
    for m in exact_matches[:5]:
        print("  ", m)
        
    # Try partial/approximate match using LIKE
    # We can split the term into words and find concepts containing all words (or most words)
    words = term.lower().split()
    if len(words) == 1:
        cursor.execute("SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ? LIMIT 10", (f"%{words[0]}%",))
    elif len(words) == 2:
        cursor.execute("SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ? AND LOWER(name) LIKE ? LIMIT 10", (f"%{words[0]}%", f"%{words[1]}%"))
    else:
        # Find concepts containing at least the first 2 words
        cursor.execute("SELECT rxcui, name, tty FROM concepts WHERE LOWER(name) LIKE ? AND LOWER(name) LIKE ? LIMIT 10", (f"%{words[0]}%", f"%{words[1]}%"))
        
    like_matches = cursor.fetchall()
    print(f"LIKE matches count (limit 10):")
    for m in like_matches:
        print("  ", m)
        
    # Let's filter by TTY
    if is_dose_term:
        target_ttys = ('SCD', 'SBD')
    else:
        target_ttys = ('IN', 'BN', 'MIN', 'PIN')
        
    # Exact or LIKE with TTY filter
    q_str = f"SELECT rxcui, name, tty FROM concepts WHERE ({' AND '.join(['LOWER(name) LIKE ?']*len(words))}) AND tty IN {target_ttys}"
    params = [f"%{w}%" for w in words]
    try:
        cursor.execute(q_str, params)
        filtered_matches = cursor.fetchall()
        print(f"Filtered (by TTY {target_ttys}) matches count: {len(filtered_matches)}")
        for m in filtered_matches[:5]:
            print("  ", m)
    except Exception as e:
        print("Error:", e)
        
    conn.close()

test_query("amlodipine", False)
test_query("amlodipine 10 mg", True)
test_query("metoprolol", False)
test_query("metoprolol succinate xl 50 mg", True)
