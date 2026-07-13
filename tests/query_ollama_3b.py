import requests
import time
import sys

sys.stdout.reconfigure(encoding='utf-8')

url = "http://localhost:11434/api/generate"
payload = {
    "model": "qwen2.5:3b",
    "prompt": "Say hello in Vietnamese.",
    "stream": False
}

print("Sending request to Ollama 3B...")
start = time.time()
try:
    r = requests.post(url, json=payload, timeout=30)
    print("Status code:", r.status_code)
    print("Response:", r.json().get("response"))
    print("Time taken:", time.time() - start)
except Exception as e:
    print("Error:", e)
