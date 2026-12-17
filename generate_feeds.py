import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone
import os
import re

FEEDS = [
    {
        "filename": "eurisy.xml",
        "title": "Eurisy Highlights",
        "url": "https://eurisy.eu" + "/highlights/",
        "article_selector": "h2",
    },
    {
        "filename": "copernicus-land.xml",
        "title": "Copernicus Land Monitoring Service News",
        "url": "https://land." + "copernicus.eu/en/news",
        "article_selector": "a[href*='/en/news/']",
    },
]

def extract_date(container):
    if container:
        text = container.get_text(" ", strip=True)
        # 1. Formaat "15 December 2026" (Eurisy)
        match_en = re.search(r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", text)
        if match_en:
            try:
                return datetime.strptime(match_en.group(1), "%d %B %Y").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        # 2. Formaat "16.12.2026" (Copernicus Land)
        match_dot = re.search(r"\b(\d{2}\.\d{2}\.\d{4})\b", text)
        if match_dot:
            try:
                return datetime.strptime(match_dot.group(1), "%d.%m.%Y").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
    return datetime.now(timezone.utc)

def build_feed(site, headers):
    response = requests.get(site["url"], headers=headers, timeout=(10, 25))
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    fg = FeedGenerator()
    fg.title(site["title"])
    fg.link(href=site["url"], rel="alternate")
    fg.description(f"Automatische RSS-feed voor {site['title']}")

    seen_links = set()
    for tag in soup.select(site["article_selector"]):
        link_tag = tag if tag.name == "a" else (tag.find("a") or tag.find_parent("a"))
        title = tag.get_text(strip=True)

        if not title or len(title) < 10:
            continue

        container = tag.parent
        for _ in range(4):
            if container:
                if not link_tag:
                    link_tag = container.find("a", href=True)
                if link_tag and container.find("p"):
                    break
                container = container.parent

        if link_tag and link_tag.get("href"):
            href = requests.compat.urljoin(site["url"], link_tag["href"])
            if href not in seen_links and href != site["url"]:
                seen_links.add(href)
                fe = fg.add_entry()
                fe.title(title)
                fe.link(href=href)
                fe.id(href)
                fe.pubDate(extract_date(container))

                p_tag = container.find("p") if container else None
                if p_tag:
                    fe.description(p_tag.get_text(strip=True))

    if len(seen_links) == 0:
        print(f"Geen artikelen gevonden voor {site['title']} (pagina laadt mogelijk traag)")
        return

    os.makedirs("feeds", exist_ok=True)
    fg.rss_file(f"feeds/{site['filename']}")
    print(f"Succes: {site['filename']} ({len(seen_links)} artikelen)")

if __name__ == "__main__":
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }
    for site in FEEDS:
        try:
            build_feed(site, headers)
        except Exception as e:
            print(f"Fout bij {site['title']}: {e}")
