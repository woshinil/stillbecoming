import base64
import datetime
import email.utils
import functools
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

TZ_CST = datetime.timezone(datetime.timedelta(hours=8))
KEEP_DAYS = 3

# 覆盖 Grok / Gemini / OpenAI / Claude / Muse / DeepSeek 官方、资讯与论坛讨论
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


def normalize_img_url(url: str) -> str:
    url = html.unescape((url or "").strip())
    if url.startswith("//"):
        url = "https:" + url
    if url.startswith(("http://", "https://")):
        return url
    return ""


def extract_image(node: ET.Element, raw_html: str) -> str:
    for el in node.iter():
        tag = el.tag.lower()
        if tag.endswith("thumbnail"):
            url = normalize_img_url(el.attrib.get("url", ""))
            if url:
                return url
        elif tag.endswith("content") and "url" in el.attrib:
            medium = el.attrib.get("medium", "").lower()
            mime = el.attrib.get("type", "").lower()
            url = normalize_img_url(el.attrib.get("url", ""))
            if url and (
                medium == "image"
                or mime.startswith("image/")
                or re.search(r"\.(jpg|jpeg|png|webp|gif)(\?|$)", url, re.I)
            ):
                return url
        elif tag.endswith("enclosure"):
            mime = el.attrib.get("type", "").lower()
            url = normalize_img_url(el.attrib.get("url", ""))
            if url and (
                mime.startswith("image/")
                or re.search(r"\.(jpg|jpeg|png|webp|gif)(\?|$)", url, re.I)
            ):
                return url
        elif tag.endswith("link") and el.attrib.get("rel", "").lower() == "enclosure":
            mime = el.attrib.get("type", "").lower()
            url = normalize_img_url(el.attrib.get("href", ""))
            if url and (
                mime.startswith("image/")
                or re.search(r"\.(jpg|jpeg|png|webp|gif)(\?|$)", url, re.I)
            ):
                return url

    if raw_html:
        unescaped = html.unescape(raw_html)
        for m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', unescaped, re.I):
            url = normalize_img_url(m.group(1))
            if url and not re.search(r"(spacer|pixel|1x1|avatar|emoji)", url, re.I):
                return url

    return ""


class MetaImage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = {}

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        a = dict(attrs)
        key = (a.get("property") or a.get("name") or "").lower()
        if key in ("og:image", "twitter:image") and a.get("content"):
            self.found.setdefault(key, a["content"].strip())


def decode_gnews_token(link: str) -> str:
    try:
        parsed = urllib.parse.urlparse(link)
        parts = [p for p in parsed.path.split("/") if p]
        if "articles" not in parts:
            return ""
        token = parts[parts.index("articles") + 1]
        padded = token + "=" * (-len(token) % 4)
        raw = base64.urlsafe_b64decode(padded)
        m = re.search(rb"https?://[^\x00-\x1f\x7f\"'<>\\\s]+", raw)
        if m:
            candidate = m.group(0).decode("utf-8", "ignore")
            if "news.google.com" not in candidate and "google.com" not in urllib.parse.urlparse(candidate).netloc:
                return candidate
    except Exception:
        pass
    return ""


@functools.lru_cache(maxsize=None)
def resolve_google_news_url(link: str) -> tuple[str, bool]:
    if "news.google.com" not in link:
        return link, False

    decoded = decode_gnews_token(link)
    if decoded:
        return decoded, False

    try:
        req = urllib.request.Request(
            link,
            headers={"User-Agent": "Mozilla/5.0 (compatible; StillBecoming/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            final_url = resp.geturl()
            if final_url and "news.google.com" not in final_url:
                return final_url, False
            body = resp.read(200_000).decode("utf-8", "ignore")
            for pat in (
                r'data-n-au=["\'](https?://[^"\']+)["\']',
                r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\'](https?://[^"\']+)["\']',
            ):
                m = re.search(pat, body, re.I)
                if m and "news.google.com" not in m.group(1) and "google.com" not in urllib.parse.urlparse(m.group(1)).netloc:
                    return html.unescape(m.group(1)), False
    except Exception:
        pass

    return link, True


def page_image(link: str) -> str:
    if not link.startswith(("http://", "https://")) or "news.google.com" in link:
        return ""
    try:
        req = urllib.request.Request(
            link,
            headers={"User-Agent": "Mozilla/5.0 (compatible; StillBecoming/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            text = resp.read(600_000).decode("utf-8", "ignore")
        parser = MetaImage()
        parser.feed(text)
        url = parser.found.get("og:image") or parser.found.get("twitter:image")
        return normalize_img_url(urllib.parse.urljoin(link, url)) if url else ""
    except Exception as e:
        print(f"No image for {link}: {e}")
        return ""


def tidy_summary(text: str) -> str:
    if "Comments URL:" not in text:
        return text[:180]
    points = re.search(r"Points:\s*(\d+)", text)
    comments = re.search(r"Comments:\s*(\d+)", text)
    if points and comments:
        return f"Hacker News 热议：{points[1]} 分，{comments[1]} 条评论"
    return "Hacker News 论坛热议"


def yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def as_text(value) -> str:
    if isinstance(value, list):
        return "\n".join(f"- {v}" for v in value)
    return value.strip() if isinstance(value, str) else ""


def split_front_matter(text: str) -> tuple[str, str] | None:
    # 只认独占一行的 ---，标题或网址里的 --- 不算分隔线
    m = re.match(r"\A---(\r?\n.*?\r?\n)---[ \t]*(?=\r?\n|\Z)(.*)\Z", text, re.DOTALL)
    return (m[1], m[2]) if m else None


def is_auto_post(filename: str, front: str) -> bool:
    if re.search(r"^auto_generated:\s*true\b", front, re.MULTILINE | re.I):
        return True
    if re.search(r"^auto_generated:\s*false\b", front, re.MULTILINE | re.I):
        return False
    if re.match(r"^\d{4}-\d{2}-\d{2}-[0-9a-f]{8}\.md$", filename) and re.search(
        r"^source:\s*", front, re.MULTILINE
    ):
        return True
    return False


def backfill_images(limit: int = 20):
    if not os.path.isdir(OUT_DIR):
        return
    done = 0
    for name in sorted(os.listdir(OUT_DIR), reverse=True):
        if done >= limit:
            break
        if not name.endswith(".md") or name == "_index.md":
            continue
        path = os.path.join(OUT_DIR, name)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        parsed = split_front_matter(text)
        if not parsed:
            continue
        front, body = parsed
        if not is_auto_post(name, front):
            continue
        if re.search(r'^(image:\s*["\']?https?://|image_checked:)', front, re.MULTILINE):
            continue
        m = re.search(r'^source:\s*"?([^"\n]+?)"?\s*$', front, re.MULTILINE)
        if not m:
            continue
        src = m.group(1).strip()
        resolved_src, _ = resolve_google_news_url(src)
        img = page_image(resolved_src)
        done += 1
        clean_front = re.sub(r'^image:\s*""\s*\n', "", front, flags=re.MULTILINE)
        line = f"image: {yaml_str(img)}" if img else "image_checked: true"
        new_front = clean_front.rstrip("\n") + f"\n{line}\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"---{new_front}---{body}")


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
    content_ns = "{http://purl.org/rss/1.0/modules/content/}encoded"

    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        raw_desc = item.findtext("description") or ""
        raw_encoded = item.findtext(content_ns) or ""
        desc = clean_html(raw_desc or raw_encoded)
        pub = parse_dt(item.findtext("pubDate") or "")
        image = extract_image(item, raw_desc + "\n" + raw_encoded)
        if title and link:
            items.append({
                "title": f"[{label}] {title}",
                "link": link,
                "summary": tidy_summary(desc),
                "dt": pub,
                "image": image,
            })

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", ns):
        title = (entry.findtext("atom:title", namespaces=ns) or "").strip()
        link_el = entry.find("atom:link", ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        raw_summary = entry.findtext("atom:summary", namespaces=ns) or ""
        raw_content = entry.findtext("atom:content", namespaces=ns) or ""
        desc = clean_html(raw_summary or raw_content)
        raw_dt = (
            entry.findtext("atom:published", namespaces=ns)
            or entry.findtext("atom:updated", namespaces=ns)
            or ""
        )
        pub = parse_dt(raw_dt)
        image = extract_image(entry, raw_summary + "\n" + raw_content)
        if title and link:
            items.append({
                "title": f"[{label}] {title}",
                "link": link,
                "summary": tidy_summary(desc),
                "dt": pub,
                "image": image,
            })

    return items


def fetch_github_updates() -> list[dict]:
    now = datetime.datetime.now(TZ_CST)
    recent_push = (now - datetime.timedelta(days=2)).strftime("%Y-%m-%d")
    recent_new = (now - datetime.timedelta(days=14)).strftime("%Y-%m-%d")
    queries = [
        f"https://api.github.com/search/repositories?q=(grok+OR+gemini+OR+openai+OR+claude+OR+deepseek+OR+muse)+created:>{recent_new}+stars:>10&sort=stars&order=desc&per_page=4",
        f"https://api.github.com/search/repositories?q=(grok+OR+gemini+OR+openai+OR+claude+OR+deepseek+OR+muse)+pushed:>{recent_push}+stars:30..5000&sort=updated&order=desc&per_page=4",
    ]
    items = []
    seen_gh = set()
    for url in queries:
        try:
            data = json.loads(fetch_url(url).decode("utf-8"))
            for repo in data.get("items", []):
                name = repo.get("full_name", "")
                link = repo.get("html_url", "")
                if not name or not link or link in seen_gh:
                    continue
                seen_gh.add(link)
                desc = (repo.get("description") or "GitHub 热门相关仓库更新").strip()
                stars = repo.get("stargazers_count", 0)
                pub = parse_dt(repo.get("pushed_at") or "")
                items.append({
                    "title": f"[GitHub ★{stars}] {name}",
                    "link": link,
                    "summary": tidy_summary(desc),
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
                head = f.read()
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

    base_url = (os.environ.get("LLM_BASE_URL", "").strip() or "https://api.deepseek.com").rstrip("/")
    model = os.environ.get("LLM_MODEL", "").strip() or "deepseek-flash"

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
    raw_link = entry["link"]
    now = datetime.datetime.now(TZ_CST)
    if (now - entry["dt"]).total_seconds() > KEEP_DAYS * 86400 or raw_link in seen:
        return False

    resolved_link, is_aggregator = resolve_google_news_url(raw_link)
    if resolved_link in seen:
        return False

    ai_res = summarize_with_llm(entry["title"], entry["summary"], resolved_link)
    if ai_res is not None and not ai_res.get("keep", True):
        return False

    ai = ai_res or {}
    final_title = as_text(ai.get("title")) or entry["title"]
    final_summary = as_text(ai.get("summary")) or entry["summary"]
    final_body = as_text(ai.get("body")) or entry["summary"]
    if is_aggregator and "聚合来源" not in final_summary:
        final_summary = f"（聚合来源）{final_summary}"
    final_body = final_body.replace("{{", "&#123;&#123;")

    image = entry.get("image", "") or page_image(resolved_link)

    dt_str = entry["dt"].strftime("%Y-%m-%dT%H:%M:%S+08:00")
    day_prefix = entry["dt"].strftime("%Y-%m-%d")
    slug = hashlib.md5(resolved_link.encode("utf-8")).hexdigest()[:8]
    filepath = os.path.join(OUT_DIR, f"{day_prefix}-{slug}.md")

    image_line = f"image: {yaml_str(image)}\n" if image else ""
    agg_line = 'source_type: "aggregator"\n' if is_aggregator else ""
    md = (
        f"---\n"
        f"title: {yaml_str(final_title)}\n"
        f"date: {dt_str}\n"
        f"source: {yaml_str(resolved_link)}\n"
        f"{agg_line}"
        f"summary: {yaml_str(final_summary)}\n"
        f"{image_line}"
        f"auto_generated: true\n"
        f"---\n\n"
        f"{final_body}\n"
    )
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(md)

    seen.add(resolved_link)
    seen.add(raw_link)
    print(f"Created {filepath}")
    return True


def cleanup_old_posts():
    if not os.path.isdir(OUT_DIR):
        return
    now = datetime.datetime.now(TZ_CST)
    for name in os.listdir(OUT_DIR):
        if not name.endswith(".md") or name == "_index.md":
            continue
        path = os.path.join(OUT_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as f:
                head = f.read()
            parsed = split_front_matter(head)
            if not parsed:
                continue
            front, _ = parsed
            if not is_auto_post(name, front):
                continue
            m = re.search(r"^date:\s*(.+)$", front, re.MULTILINE)
            if not m:
                continue
            dt = parse_dt(m.group(1).strip().strip('"').strip("'"))
            if (now - dt).total_seconds() > KEEP_DAYS * 86400:
                os.remove(path)
                print(f"Removed expired {path}")
        except Exception as e:
            print(f"Skip cleanup {path}: {e}")


def rotated_feeds() -> list[tuple[str, str]]:
    if not RSS_FEEDS:
        return []
    slot = int(datetime.datetime.now(TZ_CST).timestamp()) // 7200
    offset = slot % len(RSS_FEEDS)
    return RSS_FEEDS[offset:] + RSS_FEEDS[:offset]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cleanup_old_posts()
    backfill_images()
    seen = existing_sources()
    created = 0

    feed_entries = []
    for label, feed_url in rotated_feeds():
        try:
            entries = parse_feed(fetch_url(feed_url), label)
            feed_entries.append((label, entries))
        except Exception as e:
            print(f"Skip feed {label}: {e}")

    counts = {label: 0 for label, _ in feed_entries}
    for round_limit in (1, MAX_PER_SOURCE):
        for label, entries in feed_entries:
            if created >= MAX_NEW_PER_RUN:
                break
            for entry in entries:
                if created >= MAX_NEW_PER_RUN or counts[label] >= round_limit:
                    break
                if save_entry(entry, seen):
                    created += 1
                    counts[label] += 1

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
