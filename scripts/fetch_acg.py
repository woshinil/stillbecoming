import datetime
import email.utils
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
ARCHIVE_DAYS = 3
EXPIRE_DAYS = 15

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
ARCHIVE_FILE = "data/acg_archive.json"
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


def page_image(link: str) -> str:
    # Google News 是跳转页，抓到的只会是谷歌图标
    if not link.startswith(("http://", "https://")) or "news.google.com" in link:
        return ""
    try:
        req = urllib.request.Request(
            link, headers={"User-Agent": "Mozilla/5.0 (compatible; StillBecoming/1.0)"}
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


def backfill_images(limit: int = 20):
    # 给已有条目补图；没找到就写空值，下次不再重试
    done = 0
    for name in sorted(os.listdir(OUT_DIR), reverse=True):
        if done >= limit:
            break
        if not name.endswith(".md") or name == "_index.md":
            continue
        path = os.path.join(OUT_DIR, name)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        front = text.split("\n---", 1)[0]
        if re.search(r"^image:", front, re.MULTILINE):
            continue
        m = re.search(r'^source:[ \t]*"?([^"\n]+?)"?[ \t]*$', front, re.MULTILINE)
        if not m:
            continue
        line = f"\nimage: {yaml_str(page_image(m[1]))}"
        with open(path, "w", encoding="utf-8") as f:
            f.write(text[: m.end()] + line + text[m.end() :])
        done += 1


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


def yaml_str(value: str) -> str:
    # JSON 字符串也是合法的 YAML 字符串，引号和反斜杠会自动转义
    return json.dumps(value, ensure_ascii=False)


def read_title(quoted: str) -> str:
    try:
        return json.loads(f'"{quoted}"')
    except ValueError:
        return quoted.replace('\\"', '"')


def load_archive() -> list[dict]:
    if not os.path.isfile(ARCHIVE_FILE):
        return []
    try:
        with open(ARCHIVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_archive(items: list[dict]):
    os.makedirs(os.path.dirname(ARCHIVE_FILE), exist_ok=True)
    with open(ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def compact_and_cleanup():
    now = datetime.datetime.now(TZ_CST)
    archive = load_archive()
    archive_by_src = {x.get("source"): x for x in archive if x.get("source")}

    if os.path.isdir(OUT_DIR):
        for name in os.listdir(OUT_DIR):
            if not name.endswith(".md") or name == "_index.md":
                continue
            path = os.path.join(OUT_DIR, name)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    head = f.read(1600)
                dm = re.search(r"^date:\s*(.+)$", head, re.MULTILINE)
                if not dm:
                    continue
                dt = parse_dt(dm.group(1).strip().strip('"').strip("'"))
                age_sec = (now - dt).total_seconds()
                if age_sec > EXPIRE_DAYS * 86400:
                    os.remove(path)
                    print(f"Removed expired {path}")
                elif age_sec > ARCHIVE_DAYS * 86400:
                    tm = re.search(r'^title:\s*"((?:[^"\\]|\\.)*)"', head, re.MULTILINE)
                    sm = re.search(r'^source:\s*"([^"]+)"', head, re.MULTILINE)
                    title = read_title(tm.group(1)) if tm else name
                    source = sm.group(1).strip() if sm else ""
                    if source and source not in archive_by_src:
                        archive_by_src[source] = {
                            "title": title,
                            "date": dt.strftime("%Y-%m-%d %H:%M"),
                            "iso_date": dt.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
                            "source": source,
                        }
                    os.remove(path)
                    print(f"Archived {path}")
            except Exception as e:
                print(f"Skip compact {path}: {e}")

    kept = []
    for item in archive_by_src.values():
        dt = parse_dt(item.get("iso_date") or item.get("date") or "")
        if (now - dt).total_seconds() <= EXPIRE_DAYS * 86400:
            kept.append(item)

    kept.sort(key=lambda x: x.get("iso_date", x.get("date", "")), reverse=True)
    save_archive(kept)


def existing_sources() -> set[str]:
    seen = {x.get("source", "").strip() for x in load_archive() if x.get("source")}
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
    compact_and_cleanup()
    backfill_images()
    seen = existing_sources()
    now = datetime.datetime.now(TZ_CST)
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
            if (now - entry["dt"]).total_seconds() > ARCHIVE_DAYS * 86400:
                continue

            image = entry.get("image", "") or page_image(entry["link"])
            # 防止正文里的 {{ 被 Hugo 当成短代码，导致整站构建失败
            body = entry["summary"].replace("{{", "&#123;&#123;")
            dt_str = entry["dt"].strftime("%Y-%m-%dT%H:%M:%S+08:00")
            day_prefix = entry["dt"].strftime("%Y-%m-%d")
            slug = hashlib.md5(entry["link"].encode("utf-8")).hexdigest()[:8]
            filepath = os.path.join(OUT_DIR, f"{day_prefix}-{slug}.md")

            image_line = f'image: {yaml_str(image)}\n' if image else ""
            md = (
                f'---\n'
                f'title: {yaml_str(entry["title"])}\n'
                f'date: {dt_str}\n'
                f'source: {yaml_str(entry["link"])}\n'
                f'summary: {yaml_str(entry["summary"])}\n'
                f'{image_line}'
                f'---\n\n'
                f'{body}\n'
            )
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(md)

            seen.add(entry["link"])
            created += 1
            from_this += 1
            print(f"Created {filepath}")


if __name__ == "__main__":
    main()
