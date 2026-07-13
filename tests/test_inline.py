import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('medical_mappings_backup.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
    
print("Backup keys:", list(data.keys()))
print("Translations count:", len(data.get('translations', {})))
print("Candidates count:", len(data.get('candidates', {})))

# Print 5 sample candidates
cands = list(data.get('candidates', {}).items())
for k, v in cands[:20]:
    print(f"  {k} -> {v}")
