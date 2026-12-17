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
        "url": "https://eurisy.eu",
        "article_selector": "h2",
    },
]

def extract_date(container):
    if container:
        text = container.get_text(" ", strip=True)
        # Zoek naar patronen zoals "15 December 2026"
        match = re.search(r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", text)
        if match:
            try:
                dt = datetime.strptime(match.group(1), "%d %B %Y")
                return dt.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
    # Als een website geen datum vermeldt, gebruik dan het ophaalmoment
    return datetime.now(timezone.utc)

def build_feed(site):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }
    response = requests.get(site["url"], headers=headers, timeout=20)
    soup = BeautifulSoup(response.text, "html.parser")

    fg = FeedGenerator()
    fg.title(site["title"])
    fg.link(href=site["url"], rel="alternate")
    fg.description(f"Automatische RSS-feed voor {site['title']}")

    seen_links = set()
    for tag in soup.select(site["article_selector"]):
        title = tag.get_text(strip=True)
        link_tag = tag.find("a") or tag.find_parent("a")
        container = tag.parent
        for _ in range(3):
            if container:
                if not link_tag:
                    link_tag = container.find("a", href=True)
                if link_tag and container.find("p"):
                    break
                container = container.parent

        if link_tag and link_tag.get("href") and title:
            href = link_tag["href"]
            if not href.startswith("http"):
                href = requests.compat.urljoin(site["url"], href)

            if href not in seen_links and href != site["url"]:
                seen_links.add(href)
                fe = fg.add_entry()
                fe.title(title)
                fe.link(href=href)
                fe.id(href)
                fe.pubDate(extract_date(container))
                
                # Voeg ook meteen de korte samenvatting toe als die er staat
                p_tag = container.find("p") if container else None
                if p_tag:
                    fe.description(p_tag.get_text(strip=True))

    os.makedirs("feeds", exist_ok=True)
    fg.rss_file(f"feeds/{site['filename']}")

if __name__ == "__main__":
    for site in FEEDS:
        try:
            build_feed(site)
            print(f"Succes: {site['filename']}")
        except Exception as e:
            print(f"Fout bij {site['title']}: {e}")
