from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from .errors import InvalidURL, UnsafeDestination


def validate_public_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise InvalidURL("Only http:// and https:// URLs are supported.")
    if not parsed.hostname:
        raise InvalidURL("The URL must include a hostname.")
    if parsed.username or parsed.password:
        raise InvalidURL("URLs containing embedded credentials are not supported.")

    host = parsed.hostname.rstrip(".")
    if host.lower() == "localhost" or host.lower().endswith(".localhost"):
        raise UnsafeDestination("Localhost destinations are blocked.")

    try:
        records = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise InvalidURL(f"Could not resolve hostname: {host}") from exc

    for record in records:
        address = ipaddress.ip_address(record[4][0])
        if not address.is_global:
            raise UnsafeDestination(f"Non-public destination blocked: {address}")
    return url
