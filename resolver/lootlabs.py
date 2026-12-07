from __future__ import annotations

import re
from html.parser import HTMLParser
from mimetypes import guess_type
from urllib.parse import unquote, urljoin, urlparse


class _DirectoryLinks(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.links: list[dict[str, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = dict(attrs).get("href")
        if not href or href.startswith("?") or href in {"../", "/"} or href.endswith("/"):
            return
        absolute = urljoin(self.base_url.rstrip("/") + "/", href)
        parsed = urlparse(absolute)
        filename = unquote(parsed.path.rsplit("/", 1)[-1])
        extension = re.search(r"\.[a-zA-Z0-9]{1,10}$", filename)
        if not extension or extension.group(0).lower() in {".html", ".htm", ".php"}:
            return
        self.links.append({
            "url": absolute,
            "name": filename,
            "type": guess_type(filename)[0] or "Unknown",
        })


def extract_directory_files(html: str, base_url: str) -> list[dict[str, str]]:
    parser = _DirectoryLinks(base_url)
    parser.feed(html[:500_000])
    seen = set()
    result = []
    for item in parser.links:
        if item["url"] not in seen:
            seen.add(item["url"])
            result.append(item)
    return result
