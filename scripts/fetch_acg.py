import datetime
import email.utils
import hashlib
import html
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

TZ_CST = datetime.timezone(datetime.timedelta(hours=8))

# 纯中文动漫与游戏信源
RSS_FEEDS = [
    ("机核 / 游戏与测评", "https://www.gcores.com/rss"),
    ("巴哈姆特 GNN", "https://gnn.gamer.com.tw/rss.xml"),
    (
        "新番预告",
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote("新番 预告 OR 动画 PV")
        + "&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
    ),
    (
        "游戏测评与预告",
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote("游戏 测评 OR 新游 预告")
        + "&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
    ),
]

KEYWORDS = ("预告", "PV", "定档", "新番", "动画", "测评", "评测", "试玩", "发售", "首曝")

OUT_DIR = "content/acg"
MAX_NEW_PER_RUN = 5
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
    # 1. 优先读取 media:thumbnail / media:content / enclosure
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

    # 2. 兜底从正文 HTML 中提取第一张 <img src="...">
    if raw_html:
        unescaped = html.unescape(raw_html)
        for m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', unescaped, re.I):
            url = normalize_img_url(m.group(1))
            if url and not re.search(r"(spacer|pixel|1x1|avatar|emoji)", url, re.I):
                return url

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
        headers={"User-Agent": "StillBecoming-ACG-Fetcher/1.0"},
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
                "raw_title": title,
                "link": link,
                "summary": desc[:180],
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
                "raw_title": title,
                "link": link,
                "summary": desc[:180],
                "dt": pub,
                "image": image,
            })

    items.sort(key=lambda x: any(k in x["raw_title"] for k in KEYWORDS), reverse=True)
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
            if entry["link"] in seen:
                continue

            safe_title = entry["title"].replace('"', '\\"')
            safe_summary = entry["summary"].replace('"', '\\"')
            safe_image = entry.get("image", "").replace('"', '\\"')
            dt_str = entry["dt"].strftime("%Y-%m-%dT%H:%M:%S+08:00")
            day_prefix = entry["dt"].strftime("%Y-%m-%d")
            slug = hashlib.md5(entry["link"].encode("utf-8")).hexdigest()[:8]
            filepath = os.path.join(OUT_DIR, f"{day_prefix}-{slug}.md")

            image_line = f'image: "{safe_image}"\n' if safe_image else ""
            md = (
                f'---\n'
                f'title: "{safe_title}"\n'
                f'date: {dt_str}\n'
                f'source: "{entry["link"]}"\n'
                f'summary: "{safe_summary}"\n'
                f'{image_line}'
                f'---\n\n'
                f'{entry["summary"]}\n'
            )
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(md)

            seen.add(entry["link"])
            created += 1
            from_this += 1
            print(f"Created {filepath}")


if __name__ == "__main__":
    main()
