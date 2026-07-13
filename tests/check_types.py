import os, json, sys
sys.stdout.reconfigure(encoding='utf-8')

valid_types = {'TRIỆU_CHỨNG', 'CHẨN_ĐOÁN', 'THUỐC', 'TÊN_XÉT_NGHIỆM', 'KẾT_QUẢ_XÉT_NGHIỆM'}
d = r'D:\AIRace2\output'

bad_count = 0
empty_cand = 0
total_cand = 0
total_concepts = 0

for fn in sorted(os.listdir(d), key=lambda x: int(x.split('.')[0])):
    if not fn.endswith('.json'):
        continue
    with open(os.path.join(d, fn), encoding='utf-8') as f:
        concepts = json.load(f)
    total_concepts += len(concepts)
    for c in concepts:
        t = c.get('type', '')
        if t not in valid_types:
            print(f"{fn}: BAD TYPE = '{t}' for text='{c.get('text','')}'")
            bad_count += 1
        if t in ('THUỐC', 'CHẨN_ĐOÁN'):
            total_cand += 1
            if not c.get('candidates'):
                empty_cand += 1

print(f"\n--- Summary ---")
print(f"Total concepts: {total_concepts}")
print(f"Bad type count: {bad_count}")
print(f"Total concepts needing candidates: {total_cand}")
print(f"Empty candidates: {empty_cand} ({100*empty_cand/max(1,total_cand):.1f}%)")
