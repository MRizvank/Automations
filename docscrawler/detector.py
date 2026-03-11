# detector.py

import requests


def detect_openapi(base_url):
    candidates = [
        "/swagger.json",
        "/openapi.json",
        "/v1/swagger.json",
        "/v1/openapi.json",
        "/api-docs"
    ]

    for path in candidates:
        try:
            url = base_url.rstrip("/") + path
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                if "openapi" in response.text.lower() or "swagger" in response.text.lower():
                    print("OpenAPI detected:", url)
                    return url
        except:
            pass

    return None 