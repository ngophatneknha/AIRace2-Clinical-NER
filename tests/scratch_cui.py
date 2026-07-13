import requests
import urllib.parse
from process_all import get_rxnorm_candidates, translation_cache, tty_cache, get_cui_tty

# Let's test get_rxnorm_candidates for all sample drugs
sample_drugs = [
    "amlodipine 10 mg po daily",
    "aspirin 81 mg po daily",
    "metoprolol succinate xl 50 mg po daily",
    "guaifenesin ml po q6h:prn",
    "nystatin oral suspension 5 ml po qid:prn",
    "acetaminophen 325-650 mg po q6h:prn",
    "pravastatin 40 mg po daily",
    "docusate sodium 100 mg po bid",
    "senna 8.6 mg po bid:prn",
    "clonazepam 0.5 mg po qam:prn",
    "clonazepam 1.5 mg po qhs"
]

for d in sample_drugs:
    res = get_rxnorm_candidates(d)
    print(f"Drug: {d} -> Candidates: {res}")
