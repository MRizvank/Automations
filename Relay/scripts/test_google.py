# test_google.py
import requests
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
}
resp = requests.get("https://www.google.com/search?q=Python", headers=headers)
print(f"Status: {resp.status_code}")
print(f"Length: {len(resp.text)}")
if "BNeawe" in resp.text:
    print("Found Google BNeawe class!")
else:
    print("BNeawe not found.")
