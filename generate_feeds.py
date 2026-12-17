import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
import os

FEEDS = [
    {
        "filename": "eurisy.xml",
        "title": "Eurisy Highlights",
        "url": "https://www.eurisy.eu/highlights/",
        "article_selector": "h2",
    },
]

def build_feed(site):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    response = requests.get(site["url"], headers=headers, timeout=20)
    print(f"Statuscode voor {site['title']}: {response.status_code}")
    soup = BeautifulSoup(response.text, "html.parser")

    fg = FeedGenerator()
    fg.title(site["title"])
    fg.link(href=site["url"], rel="alternate")
    fg.description(f"Automatische RSS-feed voor {site['title']}")

    seen_links = set()
    for tag in soup.select(site["article_selector"]):
        title = tag.get_text(strip=True)
        # Zoek de link in de titel, eromheen, of in het omliggende artikelblok
        link_tag = tag.find("a") or tag.find_parent("a")
        if not link_tag:
            parent = tag.parent
            for _ in range(3):  # Kijk tot 3 niveaus omhoog in de HTML
                if parent:
                    link_tag = parent.find("a", href=True)
                    if link_tag:
                        break
                    parent = parent.parent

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

    print(f"Aantal gevonden artikelen: {len(seen_links)}")
    os.makedirs("feeds", exist_ok=True)
    fg.rss_file(f"feeds/{site['filename']}")

if __name__ == "__main__":
    for site in FEEDS:
        try:
            build_feed(site)
        except Exception as e:
            print(f"Fout bij {site['title']}: {e}")
