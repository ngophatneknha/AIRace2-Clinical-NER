import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('debai.txt', 'r', encoding='utf-8') as f:
    lines = f.readlines()
raw_text = lines[123].strip()

subs = [
  ('amlodipine 10 mg po daily', [58, 83]),
  ('aspirin 81 mg po daily', [89, 111]),
  ('metoprolol succinate xl 50 mg po daily', [117, 155]),
  ('guaifenesin ml po q6h:prn', [161, 186]),
  ('ho', [196, 198])
]

for s, expected in subs:
    idx = raw_text.find(s)
    prefix = raw_text[:idx]
    non_ascii = [c for c in prefix if ord(c) > 127]
    print(f"Sub: {s!r}")
    print(f"  Prefix: {repr(prefix)}")
    print(f"  Find: {idx}, Expected: {expected[0]}, Diff: {expected[0] - idx}")
    print(f"  Non-ASCII count: {len(non_ascii)}")
    print(f"  Non-ASCII chars: {''.join(non_ascii)}")
