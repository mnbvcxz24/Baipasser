from urllib.parse import urlparse


PROVIDERS = {
    # LootLabs / AdMaven network — domains also recognized by the reference userscript
    "lootlabs": (
        "lootlabs.gg",
        "links.lootlabs.gg",
        "loot-link.com",
        "loot-links.com",
        "lootlink.org",
        "lootlinks.co",
        "lootdest.org",
        "lootdest.com",
        "lootdest.info",
        "links-loot.com",
        "linksloot.net",
        "rapid-links.com",
        "rapid-links.net",
        "fast-links.org",
        "speedy-links.com",
        "ultra-links.net",
    ),
    # Linkvertise network
    "linkvertise": (
        "linkvertise.com",
        "linkvertise.net",
        "link-to.net",
        "link-hub.net",
        "link-target.net",
        "link-center.net",
        "direct-link.net",
    ),
    # Work.ink
    "work.ink": (
        "work.ink",
        "workink.net",
    ),
    # Lockr
    "lockr": (
        "lockr.so",
    ),
    # Boost.ink / MBoost network
    "boost.ink": (
        "boost.ink",
        "mboost.me",
        "bst.gg",
        "booo.st",
        "boostylink.com",
    ),
    # Fluxus key system
    "fluxus": (
        "flux.li",
        "fluxteam.net",
        "keysystem.fluxteam.net",
    ),
    # Rekonise
    "rekonise": (
        "rekonise.com",
        "rkns.link",
    ),
    # Sub2Unlock / Sub2Get social-lock network
    "sub2unlock": (
        "sub2unlock.com",
        "sub2unlock.net",
        "sub2unlock.me",
        "sub2get.com",
        "sub4unlock.io",
        "subfinal.com",
        "unlocknow.net",
        "ytsubme.com",
        "link4sub.com",
        "note.4sub.me",
    ),
    # Platoboost / Platorelay (Roblox executor key systems)
    "platoboost": (
        "auth.platoboost.me",
        "platoboost.com",
        "auth.platorelay.com",
        "platorelay.com",
    ),
    # Social locker sites
    "socialwolvez": (
        "socialwolvez.com",
    ),
    # AdFoc.us / Adf.ly short-link ad network
    "adfocus": (
        "adfoc.us",
        "adf.ly",
    ),
    # Cuty.io / Cety.io
    "cuty": (
        "cuty.io",
        "cety.io",
    ),
    # Shrinkme / AdShrink
    "shrinkme": (
        "shrinkme.io",
        "adshrink.it",
    ),
    # Paster.so paste+lock
    "paster": (
        "paster.so",
        "paster.gg",
    ),
}


def detect_provider(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    for provider, domains in PROVIDERS.items():
        if any(host == domain or host.endswith("." + domain) for domain in domains):
            return provider
    return None
