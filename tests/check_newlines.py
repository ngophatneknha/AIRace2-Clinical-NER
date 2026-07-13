import sys

sys.stdout.reconfigure(encoding='utf-8')

# The original text from the example output:
# text: "Danh sách thuốc trước nhập viện chính xác và đầy đủ. 1. amlodipine 10 mg po daily 2. aspirin 81 mg po daily 3. metoprolol succinate xl 50 mg po daily 4. guaifenesin ml po q6h:prn điều trị ho 5. nystatin oral suspension 5 ml po qid:prn điều trị đau nhức 6. acetaminophen 325-650 mg po q6h:prn điều trị sốt đau 7. pravastatin 40 mg po daily 8. docusate sodium 100 mg po bid điều trị táo bón 9. senna 8.6 mg po bid:prn điều trị táo bón 10. clonazepam 0.5 mg po qam:prn điều trị lo âu 11. clonazepam 1.5 mg po qhs điều trị lo âu mất ngủ"

# Let's see if we can construct a version of this text where:
# - newlines or other characters are used instead of some spaces.
# In a typical clinical note, it looks like:
# Danh sách thuốc trước nhập viện chính xác và đầy đủ.
# 1. amlodipine 10 mg po daily
# 2. aspirin 81 mg po daily
# 3. metoprolol succinate xl 50 mg po daily
# 4. guaifenesin ml po q6h:prn điều trị ho
# 5. nystatin oral suspension 5 ml po qid:prn điều trị đau nhức
# 6. acetaminophen 325-650 mg po q6h:prn điều trị sốt đau
# 7. pravastatin 40 mg po daily
# 8. docusate sodium 100 mg po bid điều trị táo bón
# 9. senna 8.6 mg po bid:prn điều trị táo bón
# 10. clonazepam 0.5 mg po qam:prn điều trị lo âu
# 11. clonazepam 1.5 mg po qhs điều trị lo âu mất ngủ

# Note that some lines also have "điều trị ho" / "điều trị đau nhức" etc.
# Is it possible that "điều trị ho" is on a new line or not?
# Let's test the character indices in a text constructed with newlines.

text_with_newlines = (
    "Danh sách thuốc trước nhập viện chính xác và đầy đủ.\n"
    "1. amlodipine 10 mg po daily\n"
    "2. aspirin 81 mg po daily\n"
    "3. metoprolol succinate xl 50 mg po daily\n"
    "4. guaifenesin ml po q6h:prn điều trị ho\n"
    "5. nystatin oral suspension 5 ml po qid:prn điều trị đau nhức\n"
    "6. acetaminophen 325-650 mg po q6h:prn điều trị sốt đau\n"
    "7. pravastatin 40 mg po daily\n"
    "8. docusate sodium 100 mg po bid điều trị táo bón\n"
    "9. senna 8.6 mg po bid:prn điều trị táo bón\n"
    "10. clonazepam 0.5 mg po qam:prn điều trị lo âu\n"
    "11. clonazepam 1.5 mg po qhs điều trị lo âu mất ngủ"
)

subs = [
  ('amlodipine 10 mg po daily', [58, 83]),
  ('aspirin 81 mg po daily', [89, 111]),
  ('metoprolol succinate xl 50 mg po daily', [117, 155]),
  ('guaifenesin ml po q6h:prn', [161, 186]),
  ('ho', [196, 198])
]

print("Testing with standard \\n:")
for s, expected in subs:
    idx = text_with_newlines.find(s)
    print(f"  {s!r}: find={idx}, expected={expected[0]}, diff={expected[0] - idx}")

print("\nTesting with \\r\\n:")
text_with_crlf = text_with_newlines.replace('\n', '\r\n')
for s, expected in subs:
    idx = text_with_crlf.find(s)
    print(f"  {s!r}: find={idx}, expected={expected[0]}, diff={expected[0] - idx}")
