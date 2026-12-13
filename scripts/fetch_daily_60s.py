"""Fetch the daily 60s news digest into data/daily_60s.json.

Only the latest issue is kept. On any failure (network, HTTP error,
malformed payload, empty news) the existing data file is left untouched.
Standard library only.
"""

import datetime
import json
import os
import urllib.request

API_URL = "https://60s.viki.moe/v2/60s"
OUT_FILE = "data/daily_60s.json"
TZ_CST = datetime.timezone(datetime.timedelta(hours=8))


def fetch_payload() -> dict | None:
    req = urllib.request.Request(
        API_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; StillbecomingDaily60s/1.0)",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
    except Exception as e:
        print(f"Skip daily 60s fetch: request failed: {e}")
        return None
    try:
        payload = json.loads(body)
    except Exception as e:
        print(f"Skip daily 60s fetch: invalid JSON: {e}")
        return None
    if not isinstance(payload, dict):
        print("Skip daily 60s fetch: payload is not an object")
        return None
    data = payload.get("data")
    if isinstance(data, dict) and data.get("news"):
        return data
    if payload.get("news"):
        return payload
    print("Skip daily 60s fetch: no news in payload")
    return None


def normalize_news(raw) -> list[str]:
    items = []
    if not isinstance(raw, list):
        return items
    for item in raw:
        if isinstance(item, str):
            text = item.strip()
        elif isinstance(item, dict):
            text = str(item.get("title") or item.get("text") or "").strip()
        else:
            text = ""
        if text:
            items.append(text)
    return items


def main():
    data = fetch_payload()
    if data is None:
        return
    news = normalize_news(data.get("news"))
    if not news:
        print("Skip daily 60s fetch: news list is empty after cleanup")
        return
    date = str(data.get("date") or "").strip() or datetime.datetime.now(TZ_CST).strftime("%Y-%m-%d")
    tip = str(data.get("tip") or "").strip()
    source = str(data.get("source") or data.get("link") or API_URL).strip() or API_URL
    record = {
        "date": date,
        "news": news,
        "tip": tip,
        "source": source,
    }
    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    tmp_file = OUT_FILE + ".tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp_file, OUT_FILE)
    print(f"Wrote {OUT_FILE}: {date}, {len(news)} items")


if __name__ == "__main__":
    main()
