from __future__ import annotations

import argparse
import json
import sys

from resolver.engine import resolve_url
from resolver.errors import ResolverError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect ordinary HTTP redirects and identify known link providers."
    )
    parser.add_argument("url", nargs="?", help="HTTP or HTTPS URL to inspect")
    parser.add_argument("--max-redirects", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    url = args.url

    if not url:
        try:
            url = input("Paste the URL to resolve: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return 1

    if not url:
        print("error: no URL was provided", file=sys.stderr)
        return 2

    try:
        result = resolve_url(
            url,
            max_redirects=args.max_redirects,
            timeout=args.timeout,
        )
    except ResolverError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    payload = result.to_dict()
    if args.as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Input:    {payload['input_url']}")
        print(f"Provider: {payload['provider'] or 'unknown'}")
        for index, hop in enumerate(payload["hops"], start=1):
            print(f"{index:>2}. {hop['status']}  {hop['url']}")
            if hop.get("location"):
                print(f"    -> {hop['location']}")
        print(f"Result:   {payload['status']}")
        print(f"Final:    {payload['final_url'] or 'not resolved'}")
        if payload.get("message"):
            print(f"Note:     {payload['message']}")
    return 0 if result.status == "resolved" else 1


if __name__ == "__main__":
    raise SystemExit(main())
