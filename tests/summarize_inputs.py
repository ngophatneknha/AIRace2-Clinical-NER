import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

input_dir = r"D:\AIRace2\input"
files = [f for f in os.listdir(input_dir) if f.endswith(".txt")]
files.sort(key=lambda x: int(os.path.splitext(x)[0]))

headers = set()
for fn in files:
    path = os.path.join(input_dir, fn)
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    for line in lines:
        line = line.strip()
        if line.startswith("- ") or line.startswith("* ") or ":" in line:
            # check headers
            parts = line.split(":")
            if len(parts) > 1 and len(parts[0]) < 50:
                headers.add(parts[0].strip())

print("Total files:", len(files))
print("Sample headers/keys found in documents:")
for h in sorted(list(headers))[:50]:
    print("  ", h)
