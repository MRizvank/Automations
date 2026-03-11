# test_google_mobile.py
import requests
headers = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1"
}
resp = requests.get("https://www.google.com/search?q=Python", headers=headers)
print(f"Status: {resp.status_code}")
if "BNeawe" in resp.text:
    print("Found Google BNeawe class!")
else:
    print("BNeawe not found.")
    # Show first 500 chars to find structure
    print(resp.text[:500])
