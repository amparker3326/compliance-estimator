import datetime
import json
import os
import sys
import urllib.error
import urllib.request

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("Missing GEMINI_API_KEY", file=sys.stderr)
    sys.exit(1)

MODEL = "gemini-3.8-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

PROMPT = (
    "Return valid JSON only with keys 'summary' (1-2 concise sentences about "
    "current SOC 2 Type I/II compliance readiness trends for B2B SaaS startups) "
    "and 'tips' (array of 3 short strings, each under 120 characters)."
)

payload = json.dumps({
    "contents": [{"parts": [{"text": PROMPT}]}],
    "generationConfig": {"responseMimeType": "application/json"},
}).encode("utf-8")

req = urllib.request.Request(
    URL,
    data=payload,
    headers={
        "Content-Type": "application/json",
        "x-goog-api-key": API_KEY,
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print(f"API error {e.code}: {e.read().decode('utf-8', errors='replace')}", file=sys.stderr)
    sys.exit(1)

text = raw["candidates"][0]["content"]["parts"][0]["text"]
parsed = json.loads(text)

# Guardrail checks before saving
if not isinstance(parsed.get("summary"), str) or not (10 <= len(parsed["summary"]) <= 500):
    raise ValueError("Invalid summary field")
tips = parsed.get("tips")
if not isinstance(tips, list) or len(tips) != 3 or not all(isinstance(t, str) and 5 <= len(t) <= 150 for t in tips):
    raise ValueError("Invalid tips field")

output = {
    "last_updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "model": MODEL,
    "summary": parsed["summary"].strip(),
    "tips": [t.strip() for t in tips],
}

with open("benchmarks.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)
    f.write("\n")

print("Updated benchmarks.json successfully.")
