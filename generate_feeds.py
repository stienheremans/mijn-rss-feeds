import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
import os

# Hier voeg je al je websites toe
FEEDS = [
    {
        "filename": "eurisy.xml",
        "title": "Eurisy Highlights",
        "url": "https://eurisy.eu",
        "article_selector": "h2",  # De HTML-tag waar de titel in staat
    },
    # Kopieer dit blokje hieronder om later meer websites toe te voegen:
    # {
    #     "filename": "tweede-site.xml",
    #     "title": "Tweede Website",
    #     "url": "https://voorbeeld.nl",
    #     "article_selector": "h3",
    # },
]

def build_feed(site):
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(site["url"], headers=headers, timeout=15)
    soup = BeautifulSoup(response.text, "html.parser")

    fg = FeedGenerator()
    fg.title(site["title"])
    fg.link(href=site["url"], rel="alternate")
    fg.description(f"Automatische RSS-feed voor {site['title']}")

    seen_links = set()
    for tag in soup.select(site["article_selector"]):
        link_tag = tag.find("a") or tag.find_parent("a")
        title = tag.get_text(strip=True)
        
        if link_tag and link_tag.get("href") and title:
            href = link_tag["href"]
            if not href.startswith("http"):
                href = requests.compat.urljoin(site["url"], href)
            
            if href not in seen_links:
                seen_links.add(href)
                fe = fg.add_entry()
                fe.title(title)
                fe.link(href=href)
                fe.id(href)

    os.makedirs("feeds", exist_ok=True)
    fg.rss_file(f"feeds/{site['filename']}")

if __name__ == "__main__":
    for site in FEEDS:
        try:
            build_feed(site)
            print(f"Succes: {site['filename']}")
        except Exception as e:
            print(f"Fout bij {site['title']}: {e}")
