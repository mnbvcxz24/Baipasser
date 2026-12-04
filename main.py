from __future__ import annotations

import argparse
import json
import sys
import webbrowser

from resolver.engine import resolve_url
from resolver.errors import ResolverError
from resolver.safety import validate_public_http_url


BANNER = r"""
 __  __ _   _ _   _ ___ ____ ____  _   _ _   _  ___
|  \/  | | | | \\ | |_ _/ ___|  _ \\| | | | | | |/ _ \\
| |\/| | | | |  \\| || | |   | |_) | | | | | | | | | |
| |  | | |_| | |\\  || | |___|  _ <| |_| | |_| | |_| |
|_|  |_|\\___/|_| \\_|___\\____|_| \\_\\___/ \\___/ \\___/
                 LINK INSPECTION TOOL
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect public redirects and manually resume provider checkpoints."
    )
    parser.add_argument("url", nargs="?", help="HTTP or HTTPS URL to inspect")
    parser.add_argument("--max-redirects", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Stop at checkpoints without prompting for a manual resume URL.",
    )
    return parser


def print_result(result, *, heading: str = "RESOLUTION") -> None:
    payload = result.to_dict()
    print(f"\n[{heading}]")
    print(f" Provider : {payload['provider'] or 'Unknown'}")
    print(f" Status   : {payload['status'].replace('_', ' ').upper()}")
    print(f" Hops     : {len(payload['hops'])}")
    print(f" Final    : {payload['final_url'] or 'Not resolved'}")
    if payload.get("message"):
        print(f" Info     : {payload['message']}")


def resolve_interactive(url: str, args):
    result = resolve_url(url, max_redirects=args.max_redirects, timeout=args.timeout)
    print_result(result)

    if result.status != "provider_checkpoint_required" or args.no_interactive:
        return result

    checkpoint_url = result.final_url or url
    print("\n[MANUAL CHECKPOINT]")
    print(" This provider requires steps that must be completed by you.")
    print(" 1. Open the checkpoint page in your browser.")
    print(" 2. Complete the provider's steps yourself.")
    print(" 3. Copy the destination URL shown after completion.")
    print("\n No ads, CAPTCHA, offers, or key-system steps are automated.")

    try:
        choice = input("\nOpen checkpoint in your default browser? [Y/n]: ").strip().lower()
        if choice in ("", "y", "yes"):
            webbrowser.open(checkpoint_url)
        resumed_url = input("Paste the URL you reached after completing the steps: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nManual resume cancelled.")
        return result

    if not resumed_url:
        print("No resume URL entered. The checkpoint remains unresolved.")
        return result

    try:
        resumed_url = validate_public_http_url(resumed_url)
        if resumed_url == validate_public_http_url(checkpoint_url):
            print("That is still the checkpoint URL. No further request was made.")
            return result
        resumed = resolve_url(
            resumed_url,
            max_redirects=args.max_redirects,
            timeout=args.timeout,
        )
    except ResolverError as exc:
        print(f"Invalid resume URL: {exc}")
        return result

    print_result(resumed, heading="MANUAL RESUME RESULT")
    return resumed


def main() -> int:
    args = build_parser().parse_args()
    url = args.url

    if not url:
        try:
            url = input("\n Paste a link to inspect: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return 1

    if not url:
        print("No URL was provided.", file=sys.stderr)
        return 2

    try:
        if args.as_json:
            result = resolve_url(
                url,
                max_redirects=args.max_redirects,
                timeout=args.timeout,
            )
            print(json.dumps(result.to_dict(), indent=2))
        else:
            print(BANNER)
            result = resolve_interactive(url, args)
    except ResolverError as exc:
        print(f"Resolver error: {exc}", file=sys.stderr)
        return 2

    return 0 if result.status == "resolved" else 1


if __name__ == "__main__":
    raise SystemExit(main())
