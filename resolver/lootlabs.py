from __future__ import annotations

import base64
import json
import re
from html.parser import HTMLParser
from mimetypes import guess_type
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from .errors import InvalidURL
from .safety import validate_public_http_url


def _decode_json_payload(value: str) -> dict:
    value = unquote(value).strip()
    try:
        first = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)).decode("utf-8")
    except Exception as exc:
        raise InvalidURL("LootLabs cc parameter is not valid URL-safe Base64.") from exc

    try:
        data = json.loads(first)
    except json.JSONDecodeError:
        try:
            second = base64.b64decode(first + "=" * (-len(first) % 4)).decode("utf-8")
            data = json.loads(second)
        except Exception as exc:
            raise InvalidURL("LootLabs cc parameter did not contain valid encoded JSON.") from exc

    if not isinstance(data, dict):
        raise InvalidURL("LootLabs cc payload must be a JSON object.")
    return data


def extract_lootlabs_destination(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.hostname not in {"loot-reward.com", "www.loot-reward.com"}:
        return None
    if parsed.path.rstrip("/") != "/t":
        return None

    values = parse_qs(parsed.query, keep_blank_values=True).get("cc")
    if not values or not values[0]:
        return None

    payload = _decode_json_payload(values[0])
    destination = payload.get("link")
    if not isinstance(destination, str) or not destination.strip():
        raise InvalidURL("LootLabs cc payload does not contain a destination link.")
    return validate_public_http_url(destination.strip())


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
