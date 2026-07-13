import sqlite3

def inspect_db(db_path):
    print(f"\n=== INSPECTING {db_path} ===")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    print("Tables:", tables)
    
    for table in tables:
        print(f"\nTable: {table}")
        # Get schema
        cursor.execute(f"PRAGMA table_info({table});")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  Col: {col[1]} ({col[2]})")
            
        # Get sample rows
        cursor.execute(f"SELECT * FROM {table} LIMIT 3;")
        rows = cursor.fetchall()
        print("  Sample rows:")
        for r in rows:
            print("   ", r)
            
    conn.close()

inspect_db("RxNorm_Data/rxnorm_crawled.db")
inspect_db("ICD10_Data/icd10_crawled.db")
