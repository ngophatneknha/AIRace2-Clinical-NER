import requests

cui = "308135"
url = f"https://rxnav.nlm.nih.gov/REST/rxcui/{cui}/property.json?propName=TTY"
r = requests.get(url)
print("TTY Status:", r.status_code)
print("TTY Data:", r.json())

# Let's also check rxcui properties
url_all = f"https://rxnav.nlm.nih.gov/REST/rxcui/{cui}/properties.json"
r_all = requests.get(url_all)
print("Properties Status:", r_all.status_code)
print("Properties Data:", r_all.json())
