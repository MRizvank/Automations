# tools/api_tester.py

import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("SMARTFLO_BASE_URL")

# 🔥 In-memory token storage
SESSION = {
    "token": None
}


def set_token(token: str):
    SESSION["token"] = token


def test_api(method, url, headers=None, body=None):

    if not BASE_URL:
        return {"error": "SMARTFLO_BASE_URL not set"}

    # Fix relative URLs
    if not url.startswith("http"):
        url = BASE_URL.rstrip("/") + "/" + url.lstrip("/")

    default_headers = {
        "Content-Type": "application/json"
    }

    # Inject token automatically if exists
    if SESSION["token"]:
        default_headers["Authorization"] = f"Bearer {SESSION['token']}"

    final_headers = {**default_headers, **(headers or {})}

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=final_headers,
            json=body if body else None,
            timeout=30
        )

        # 🔥 If login endpoint, auto-capture token
        if "login" in url.lower():
            try:
                data = response.json()
                token = data.get("token") or data.get("access_token")
                if token:
                    set_token(token)
                    return {
                        "status_code": response.status_code,
                        "message": "Login successful. Token stored.",
                        "response": data
                    }
            except:
                pass

        try:
            return {
                "status_code": response.status_code,
                "response": response.json()
            }
        except:
            return {
                "status_code": response.status_code,
                "response": response.text[:2000]
            }

    except Exception as e:
        return {"error": str(e)}