"""Update .env with a replacement GITHUB_TOKEN, then verify it against the API.

Run through openchamber_secret so the value never appears in chat, logs or the
repository. Prints only length and success/failure, never the token itself.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"

token = os.environ.get("GITHUB_TOKEN_NEW", "").strip()
if not token:
    raise SystemExit("GITHUB_TOKEN_NEW is empty")

lines = ENV.read_text(encoding="utf-8").splitlines()
out = []
replaced = False
for line in lines:
    if line.strip().startswith("GITHUB_TOKEN="):
        out.append(f"GITHUB_TOKEN={token}")
        replaced = True
    else:
        out.append(line)
if not replaced:
    out.append(f"GITHUB_TOKEN={token}")
ENV.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f".env updated: GITHUB_TOKEN ({len(token)} chars)")

req = urllib.request.Request(
    "https://api.github.com/search/repositories?q=stars:>1000&per_page=1",
    headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
             "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "DailyVibeEngine/0.1"},
)
try:
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode())
    print(f"verified: HTTP {resp.status}, total_count={data.get('total_count')}")
except urllib.error.HTTPError as exc:
    print(f"FAILED: HTTP {exc.code} — token not accepted")
except Exception as exc:
    print(f"FAILED: {type(exc).__name__}: {exc}")