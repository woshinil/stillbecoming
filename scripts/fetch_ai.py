import datetime
import hashlib
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

# 可随时增删 RSS 源；如果拿到 aihot.news 的具体 RSS 地址也可以直接加进来
RSS_FEEDS = [
    "https://openai.com/news/rss.xml",
    "https://huggingface.co/blog/feed.xml",
    "https://simonwillison.net/atom/everything/",
]

OUT_DIR = "content/ai"
MAX_NEW_PER_RUN = 3


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_url(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "StillBecoming-AI-Fetcher/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_feed(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items = []

    # RSS 2.0
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = clean_html(item.findtext("description") or "")
        if title and link:
            items.append({"title": title, "link": link, "summary": desc[:180]})

    # Atom
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", ns):
        title = (entry.findtext("atom:title", namespaces=ns) or "").strip()
        link_el = entry.find("atom:link", ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        desc = clean_html(
            entry.findtext("atom:summary", namespaces=ns)
            or entry.findtext("atom:content", namespaces=ns)
            or ""
        )
        if title and link:
            items.append({"title": title, "link": link, "summary": desc[:180]})

    return items


def existing_sources() -> set[str]:
    seen = set()
    if not os.path.isdir(OUT_DIR):
        return seen
    for name in os.listdir(OUT_DIR):
        if not name.endswith(".md"):
            continue
        path = os.path.join(OUT_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as f:
                head = f.read(1200)
            m = re.search(r'^source:\s*"([^"]+)"', head, re.MULTILINE)
            if m:
                seen.add(m.group(1).strip())
        except Exception:
            pass
    return seen


def summarize_with_llm(title: str, summary: str, link: str) -> dict | None:
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not api_key:
        return None

    base_url = os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "deepseek-chat").strip()

    prompt = (
        "你是个人 AI 情报编辑。请评估以下资讯是否值得收录，并输出严格 JSON："
        '{"keep": true/false, "title": "中文标题", "summary": "一句中文摘要(60字内)", "body": "2-3条中文要点"}\n'
        f"原标题：{title}\n原文摘要：{summary}\n链接：{link}"
    )

    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", content, re.DOTALL)
        if m:
            return json.loads(m.group(0))
    except Exception as e:
        print(f"LLM failed, falling back to RSS: {e}")
    return None


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    seen = existing_sources()
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")
    created = 0

    for feed_url in RSS_FEEDS:
        if created >= MAX_NEW_PER_RUN:
            break
        try:
            xml_bytes = fetch_url(feed_url)
            entries = parse_feed(xml_bytes)
        except Exception as e:
            print(f"Skip feed {feed_url}: {e}")
            continue

        for entry in entries:
            if created >= MAX_NEW_PER_RUN:
                break
            if entry["link"] in seen:
                continue

            ai_res = summarize_with_llm(entry["title"], entry["summary"], entry["link"])
            if ai_res is not None and not ai_res.get("keep", True):
                continue

            final_title = (ai_res["title"] if ai_res and ai_res.get("title") else entry["title"]).replace('"', '\\"')
            final_summary = (ai_res["summary"] if ai_res and ai_res.get("summary") else entry["summary"]).replace('"', '\\"')
            final_body = ai_res["body"] if ai_res and ai_res.get("body") else entry["summary"]

            slug = hashlib.md5(entry["link"].encode("utf-8")).hexdigest()[:8]
            filename = f"{today}-{slug}.md"
            filepath = os.path.join(OUT_DIR, filename)

            md = (
                f'---\n'
                f'title: "{final_title}"\n'
                f'date: {today}\n'
                f'status: "种子"\n'
                f'source: "{entry["link"]}"\n'
                f'summary: "{final_summary}"\n'
                f'---\n\n'
                f'{final_body}\n'
            )
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(md)

            seen.add(entry["link"])
            created += 1
            print(f"Created {filepath}")


if __name__ == "__main__":
    main()
