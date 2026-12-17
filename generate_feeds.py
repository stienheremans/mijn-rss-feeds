import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone
import os
import re

FEEDS = [
    {
        "type": "html",
        "filename": "eurisy.xml",
        "title": "Eurisy Highlights",
        "url": "https://eurisy.eu" + "/highlights/",
        "article_selector": "h2",
    },
    {
        "type": "plone_api",
        "filename": "copernicus-land.xml",
        "title": "Copernicus Land Monitoring Service News",
        "url": "https://land." + "copernicus.eu/en/news",
        "api_url": "https://land." + "copernicus.eu/++api++/@search?portal_type=News%20Item&sort_on=effective&sort_order=descending&b_size=20&metadata_fields=effective&metadata_fields=description",
    },


]

def extract_date(container):
    if container:
        text = container.get_text(" ", strip=True)
        match_en = re.search(r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", text)
        if match_en:
            try:
                return datetime.strptime(match_en.group(1), "%d %B %Y").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
    return datetime.now(timezone.utc)

def build_html_feed(site, headers):
    response = requests.get(site["url"], headers=headers, timeout=(5, 15))
    response.raise_for_status()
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
        for _ in range(4):
            if container:
                if not link_tag:
                    link_tag = container.find("a", href=True)
                if link_tag and container.find("p"):
                    break
                container = container.parent

        if link_tag and link_tag.get("href") and title:
            href = requests.compat.urljoin(site["url"], link_tag["href"])
            if href not in seen_links and href != site["url"]:
                seen_links.add(href)
                fe = fg.add_entry()
                fe.title(title)
                fe.link(href=href)
                fe.id(href)
                fe.pubDate(extract_date(container))
                if container and container.find("p"):
                    fe.description(container.find("p").get_text(strip=True))

    print(f"Succes (HTML): {site['filename']} ({len(seen_links)} artikelen)")
    return fg

def build_plone_feed(site, headers):
    api_headers = {**headers, "Accept": "application/json"}
    response = requests.get(site["api_url"], headers=api_headers, timeout=(5, 15))
    response.raise_for_status()
    data = response.json()

    fg = FeedGenerator()
    fg.title(site["title"])
    fg.link(href=site["url"], rel="alternate")
    fg.description(f"Automatische RSS-feed voor {site['title']}")

    items = data.get("items", [])
    for item in items:
        title = item.get("title")
        href = item.get("@id", "").replace("/++api++", "")
        if title and href:
            fe = fg.add_entry()
            fe.title(title)
            fe.link(href=href)
            fe.id(href)
            if item.get("description"):
                fe.description(item["description"])
            date_str = item.get("effective") or item.get("created")
            if date_str:
                try:
                    fe.pubDate(datetime.fromisoformat(date_str.replace("Z", "+00:00")))
                except ValueError:
                    fe.pubDate(datetime.now(timezone.utc))
            else:
                fe.pubDate(datetime.now(timezone.utc))

    print(f"Succes (API): {site['filename']} ({len(items)} artikelen)")
    return fg

if __name__ == "__main__":
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }
    os.makedirs("feeds", exist_ok=True)
    for site in FEEDS:
        try:
            if site.get("type") == "plone_api":
                fg = build_plone_feed(site, headers)
            else:
                fg = build_html_feed(site, headers)
            fg.rss_file(f"feeds/{site['filename']}")
        except Exception as e:
            print(f"Fout bij {site['title']}: {e}")
