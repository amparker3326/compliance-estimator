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

MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
]

PROMPT = (
    "Return valid JSON only with keys 'summary' (1-2 concise sentences about "
    "current SOC 2 Type I/II compliance readiness trends for B2B SaaS startups) "
    "and 'tips' (array of 3 short strings, each under 120 characters)."
)

payload = json.dumps({
    "contents": [{"parts": [{"text": PROMPT}]}],
    "generationConfig": {"responseMimeType": "application/json"},
}).encode("utf-8")

last_error = None
for model in MODELS:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": API_KEY,
        },
        method="POST",
    )
    try:
        print(f"Trying {model}...")
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        text = raw["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)

        # Guardrail checks before saving
        summary = parsed.get("summary")
        tips = parsed.get("tips")
        if not isinstance(summary, str) or not (10 <= len(summary) <= 500):
            raise ValueError("Invalid summary field")
        if (
            not isinstance(tips, list)
            or len(tips) != 3
            or not all(isinstance(t, str) and 5 <= len(t) <= 150 for t in tips)
        ):
            raise ValueError("Invalid tips field")

        output = {
            "last_updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "model": model,
            "summary": summary.strip(),
            "tips": [t.strip() for t in tips],
        }
        with open("benchmarks.json", "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2)
            f.write("\n")

        print(f"Updated benchmarks.json successfully using {model}.")
        sys.exit(0)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError) as e:
        last_error = f"{model}: {e}"
        print(f"Skipped {last_error}", file=sys.stderr)

print(f"All models failed. Last error: {last_error}", file=sys.stderr)
sys.exit(1)
