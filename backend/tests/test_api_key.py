"""
test_api_key.py
───────────────
Quick one-off script to verify the cricketdata.org API key works.
Run with:  python tests/test_api_key.py
(Not a pytest test — just a manual check.)
"""

import httpx
import json
import sys
import os
from pathlib import Path

# Load .env manually so we don't need the full app stack
env_path = Path(__file__).resolve().parents[2] / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

API_KEY = os.environ.get("CRICKET_API_KEY", "")
BASE_URL = os.environ.get("CRICKET_API_BASE_URL", "https://api.cricapi.com/v1")

if not API_KEY or API_KEY == "paste_your_key_here":
    print("ERROR: CRICKET_API_KEY not set in .env")
    sys.exit(1)

print(f"Testing API key: {API_KEY[:8]}...")
print(f"Endpoint: {BASE_URL}/currentMatches\n")

try:
    r = httpx.get(
        f"{BASE_URL}/currentMatches",
        params={"apikey": API_KEY, "offset": 0},
        timeout=10,
    )
    print(f"HTTP status  : {r.status_code}")
    data = r.json()
    print(f"API status   : {data.get('status')}")
    info = data.get("info", {})
    print(f"Hits used    : {info.get('hitsUsed', 'N/A')}")
    print(f"Hits limit   : {info.get('hitsLimit', 'N/A')}")
    print(f"Hits left    : {info.get('hitsUsed', 0)} / {info.get('hitsLimit', 100)}")

    matches = data.get("data", [])
    print(f"Live matches : {len(matches)}")
    if matches:
        m = matches[0]
        print(f"\nFirst match  : {m.get('name')}")
        print(f"Status       : {m.get('status')}")
        print(f"Match type   : {m.get('matchType', 'N/A')}")
    elif data.get("status") == "success":
        print("(No live matches right now — that is normal outside match hours)")

    if data.get("status") == "success":
        print("\n✓ API key is valid and working.")
    else:
        print(f"\n✗ API returned status: {data.get('status')}")
        print(f"  Message: {data.get('message', 'none')}")
        sys.exit(1)

except httpx.TimeoutException:
    print("ERROR: Request timed out. Check your internet connection.")
    sys.exit(1)
except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)
