import re
import json

def levenshtein_distance(s1, s2):
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
        
    return previous_row[-1]

def fuzzy_locate(full_text, query_text, threshold=0.25):
    # Split query into words
    words = [w for w in query_text.split() if len(w) >= 3]
    if not words:
        words = query_text.split()
    if not words:
        return None
        
    # Find the longest word
    words.sort(key=len, reverse=True)
    anchor = words[0]
    
    full_text_lower = full_text.lower()
    anchor_lower = anchor.lower()
    
    best_match = None
    min_dist = float('inf')
    
    idx = 0
    while True:
        idx = full_text_lower.find(anchor_lower, idx)
        if idx == -1:
            break
            
        start_search = max(0, idx - len(query_text) - 5)
        end_search = min(len(full_text), idx + len(query_text) + len(anchor) + 5)
        
        q_len = len(query_text)
        for w_len in range(max(1, q_len - 5), q_len + 6):
            for s_pos in range(start_search, end_search - w_len + 1):
                sub = full_text[s_pos:s_pos+w_len]
                dist = levenshtein_distance(sub.lower(), query_text.lower())
                if dist < min_dist:
                    min_dist = dist
                    best_match = (s_pos, s_pos + w_len, sub)
        
        idx += 1
        
    if best_match and (min_dist / len(query_text)) <= threshold:
        return best_match
    return None

# Test with 20.txt content
with open(r"D:\AIRace2\input\20.txt", "r", encoding="utf-8", newline="") as f:
    text_20 = f.read()

# Let's test the items that had warnings:
warnings = [
    'riối loạn dáng đi với nhiều lần ngã',
    'chụp x-quang ngực mức nước-khí',
    'đau bụng vùng thượng vị', # should fail (hallucination)
    'buồn nôn' # should fail (hallucination)
]

print("Running fuzzy matching test:")
for w in warnings:
    res = fuzzy_locate(text_20, w)
    if res:
        print(f"Match found for '{w}':")
        print(f"  Text: {repr(res[2])}")
        print(f"  Pos:  [{res[0]}, {res[1]}]")
    else:
        print(f"No match found for '{w}' (correctly discarded if hallucinated)")
