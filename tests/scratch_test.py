from process_all import process_file
import os, json
from local_evaluate import SAMPLE_TEXT, GROUND_TRUTH

temp_file = 'sample_test.txt'
with open(temp_file, 'w', encoding='utf-8') as f:
    f.write(SAMPLE_TEXT)
res = process_file(temp_file)
if os.path.exists(temp_file):
    os.remove(temp_file)

print('PREDICTIONS:')
for r in res:
    print(f"text={repr(r['text'])}, type={r['type']}, assertions={r.get('assertions')}, candidates={r.get('candidates')}")
    
print('\nGROUND TRUTH:')
for g in GROUND_TRUTH:
    print(f"text={repr(g['text'])}, type={g['type']}, assertions={g.get('assertions')}, candidates={g.get('candidates')}")
