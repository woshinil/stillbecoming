import datetime
import email.utils
import hashlib
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

TZ_CST = datetime.timezone(datetime.timedelta(hours=8))

RSS_FEEDS = [
    ("Gemini / Google AI", "https://blog.google/innovation-and-ai/technology/ai/rss/"),
    ("Gemini / DeepMind", "https://deepmind.google/blog/rss.xml"),
    ("OpenAI 官方", "https://openai.com/news/rss.xml"),
    ("Claude / Anthropic", "https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/anthropic-news.xml"),
    ("Claude 资讯", "https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/claude-news.xml"),
    ("Grok / xAI", "https://raw.githubusercontent.com/alan-turing-institute/ai-rss-feeds/main/feeds/spacex-ai-news.xml"),
    ("Grok 动态", "https://news.google.com/rss/search?q=xAI+Grok&hl=en-US&gl=US&ceid=US:en"),
    ("Muse / Meta AI", "https://news.google.com/rss/search?q=Meta+AI+OR+Muse+Spark&hl=en-US&gl=US&ceid=US:en"),
    ("DeepSeek 动态", "https://news.google.com/rss/search?q=DeepSeek+AI&hl=en-US&gl=US&ceid=US:en"),
    ("Hacker News 论坛", "https://hnrss.org/newest?q=Grok+OR+Gemini+OR+OpenAI+OR+Claude+OR+DeepSeek+OR+Muse&points=20"),
]

OUT_DIR = "content/ai"
MAX_NEW_PER_RUN = 10
MAX_PER_SOURCE = 2


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_image(node: ET.Element, raw_html: str) -> str:
    for tag_suffix in ("thumbnail", "content"):
        for child in node.iter():
            if child.tag.endswith("}" + tag_suffix) or child.tag == tag_suffix:
                url = (child.attrib.get("url") or "").strip()
                medium = (child.attrib.get("medium") or "").lower()
                mtype = (child.attrib.get("type") or "").lower()
                if url.startswith("http") and (
                    medium == "image"
                    or mtype.startswith("image/")
                    or tag_suffix == "thumbnail"
                    or re.search(r"\.(jpg|jpeg|png|webp|gif)(\?|$)", url, re.I)
                ):
                    return url
    for enc in node.findall("enclosure"):
        url = (enc.attrib.get("url") or "").strip()
        mtype = (enc.attrib.get("type") or "").lower()
        if url.startswith("http") and (
            mtype.startswith("image/") or re.search(r"\.(jpg|jpeg|png|webp|gif)(\?|$)", url, re.I)
        ):
            return url
    if raw_html:
        m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', html.unescape(raw_html), re.I)
        if m:
            return m.group(1).strip()
    return ""


def parse_dt(raw: str) -> datetime.datetime:
    now = datetime.datetime.now(TZ_CST)
    if not raw:
        return now
    raw = raw.strip()
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(TZ_CST)
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(TZ_CST)
    except Exception:
        return now


def fetch_url(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "StillBecoming-AI-Fetcher/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_feed(xml_bytes: bytes, label: str) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items = []

    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        raw_desc = item.findtext("description") or ""
        for child in item:
            if child.tag.endswith("encoded") and child.text:
                raw_desc = child.text + " " + raw_desc
        desc = clean_html(raw_desc)
        pub = parse_dt(item.findtext("pubDate") or "")
        img = extract_image(item, raw_desc)
        if title and link:
            items.append({
                "title": f"[{label}] {title}",
                "link": link,
                "summary": desc[:180],
                "dt": pub,
                "image": img,
            })

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", ns):
        title = (entry.findtext("atom:title", namespaces=ns) or "").strip()
        link_el = entry.find("atom:link", ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        raw_desc = (
            entry.findtext("atom:content", namespaces=ns)
            or entry.findtext("atom:summary", namespaces=ns)
            or ""
        )
        desc = clean_html(raw_desc)
        raw_dt = (
            entry.findtext("atom:published", namespaces=ns)
            or entry.findtext("atom:updated", namespaces=ns)
            or ""
        )
        pub = parse_dt(raw_dt)
        img = extract_image(entry, raw_desc)
        if title and link:
            items.append({
                "title": f"[{label}] {title}",
                "link": link,
                "summary": desc[:180],
                "dt": pub,
                "image": img,
            })

    return items


def fetch_github_updates() -> list[dict]:
    since = (datetime.datetime.now(TZ_CST) - datetime.timedelta(days=3)).strftime("%Y-%m-%d")
    url = (
        f"https://api.github.com/search/repositories"
        f"?q=(grok+OR+gemini+OR+openai+OR+claude+OR+deepseek+OR+muse)+pushed:>{since}"
        f"&sort=stars&order=desc&per_page=5"
    )
    items = []
    try:
        data = json.loads(fetch_url(url).decode("utf-8"))
        for repo in data.get("items", []):
            name = repo.get("full_name", "")
            link = repo.get("html_url", "")
            desc = (repo.get("description") or "GitHub 热门相关仓库更新").strip()
            stars = repo.get("stargazers_count", 0)
            pub = parse_dt(repo.get("pushed_at") or "")
            if name and link:
                items.append({
                    "title": f"[GitHub ★{stars}] {name}",
                    "link": link,
                    "summary": desc[:180],
                    "dt": pub,
                    "image": "",
                })
    except Exception as e:
        print(f"Skip GitHub search: {e}")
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
        "你是个人 AI 情报网站编辑。请评估以下资讯是否值得收录，并输出严格 JSON："
        '{"keep": true/false, "title": "简洁准确的中文标题(保留来源前缀)", "summary": "一句中文摘要(60字内)", "body": "2-3条中文事实要点"}\n'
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


def save_entry(entry: dict, seen: set[str]) -> bool:
    if entry["link"] in seen:
        return False

    ai_res = summarize_with_llm(entry["title"], entry["summary"], entry["link"])
    if ai_res is not None and not ai_res.get("keep", True):
        return False

    final_title = (ai_res["title"] if ai_res and ai_res.get("title") else entry["title"]).replace('"', '\\"')
    final_summary = (ai_res["summary"] if ai_res and ai_res.get("summary") else entry["summary"]).replace('"', '\\"')
    final_body = ai_res["body"] if ai_res and ai_res.get("body") else entry["summary"]

    dt_str = entry["dt"].strftime("%Y-%m-%dT%H:%M:%S+08:00")
    day_prefix = entry["dt"].strftime("%Y-%m-%d")
    slug = hashlib.md5(entry["link"].encode("utf-8")).hexdigest()[:8]
    filepath = os.path.join(OUT_DIR, f"{day_prefix}-{slug}.md")

    image_line = f'image: "{entry["image"]}"\n' if entry.get("image") else ""

    md = (
        f'---\n'
        f'title: "{final_title}"\n'
        f'date: {dt_str}\n'
        f'source: "{entry["link"]}"\n'
        f'{image_line}'
        f'summary: "{final_summary}"\n'
        f'---\n\n'
        f'{final_body}\n'
    )
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(md)

    seen.add(entry["link"])
    print(f"Created {filepath}")
    return True


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    seen = existing_sources()
    created = 0

    for label, feed_url in RSS_FEEDS:
        if created >= MAX_NEW_PER_RUN:
            break
        try:
            entries = parse_feed(fetch_url(feed_url), label)
        except Exception as e:
            print(f"Skip feed {label}: {e}")
            continue

        from_this = 0
        for entry in entries:
            if created >= MAX_NEW_PER_RUN or from_this >= MAX_PER_SOURCE:
                break
            if save_entry(entry, seen):
                created += 1
                from_this += 1

    if created < MAX_NEW_PER_RUN:
        from_gh = 0
        for entry in fetch_github_updates():
            if created >= MAX_NEW_PER_RUN or from_gh >= MAX_PER_SOURCE:
                break
            if save_entry(entry, seen):
                created += 1
                from_gh += 1


if __name__ == "__main__":
    main()
