def locate_positions(full_text, concepts):
    # concepts is a list of dicts: [{'text': '...', 'type': '...', 'assertions': '...'}]
    # We want to find the positions in order.
    results = []
    current_idx = 0
    for c in concepts:
        text_to_find = c['text']
        # Find next occurrence of text_to_find starting from current_idx
        idx = full_text.find(text_to_find, current_idx)
        if idx == -1:
            # Fallback: search from beginning if not found from current_idx
            idx = full_text.find(text_to_find, 0)
        
        if idx != -1:
            start = idx
            end = idx + len(text_to_find)
            c_copy = c.copy()
            c_copy['position'] = [start, end]
            results.append(c_copy)
            # Update current_idx to end of match
            current_idx = end
        else:
            print(f"Warning: could not locate {repr(text_to_find)} in text")
            # Append without position or fallback to [0, 0]
            c_copy = c.copy()
            c_copy['position'] = [0, 0]
            results.append(c_copy)
    return results

# Test
text = "Danh sách thuốc trước nhập viện. 1. amlodipine 10 mg po daily 2. aspirin 81 mg po daily 3. clonazepam điều trị lo âu 4. clonazepam điều trị lo âu mất ngủ"
extracted = [
    {'text': 'amlodipine 10 mg po daily', 'type': 'THUỐC'},
    {'text': 'aspirin 81 mg po daily', 'type': 'THUỐC'},
    {'text': 'clonazepam', 'type': 'THUỐC'},
    {'text': 'lo âu', 'type': 'TRIỆU_CHỨNG'},
    {'text': 'clonazepam', 'type': 'THUỐC'},
    {'text': 'lo âu', 'type': 'TRIỆU_CHỨNG'},
    {'text': 'mất ngủ', 'type': 'TRIỆU_CHỨNG'}
]

res = locate_positions(text, extracted)
for r in res:
    print(r['text'], "->", r['position'], "-> slice:", repr(text[r['position'][0]:r['position'][1]]))
