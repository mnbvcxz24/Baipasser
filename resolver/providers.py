from urllib.parse import urlparse


PROVIDERS = {
    "lootlabs": ("loot-links.com", "lootlabs.gg", "lootdest.org"),
    "linkvertise": ("linkvertise.com", "linkvertise.net"),
    "work.ink": ("work.ink", "workink.net"),
    "boost.ink": ("boost.ink",),
}


def detect_provider(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    for provider, domains in PROVIDERS.items():
        if any(host == domain or host.endswith("." + domain) for domain in domains):
            return provider
    return None
