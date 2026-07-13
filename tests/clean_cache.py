import json, sys
sys.stdout.reconfigure(encoding='utf-8')

MAPPINGS_FILE = r"D:\AIRace2\medical_mappings.json"

with open(MAPPINGS_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

# Remove empty candidate entries so they get re-queried with improved logic
candidates = data.get("candidates", {})
empty_keys = [k for k, v in candidates.items() if not v]
for k in empty_keys:
    del candidates[k]

print(f"Removed {len(empty_keys)} empty candidate cache entries")
print(f"Remaining: {len(candidates)} cached candidates")

with open(MAPPINGS_FILE, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
print("Saved.")
