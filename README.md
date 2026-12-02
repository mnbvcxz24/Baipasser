# Universal Link Resolver

A small, extensible Python CLI for inspecting URLs, identifying known link providers, and following ordinary HTTP redirects.

> **Scope:** This project performs normal HTTP navigation only. It does not complete ad missions, defeat CAPTCHAs or Turnstile, spoof browser/device signals, reuse private session tokens, or evade access controls. If a provider requires a human step or authenticated access, the resolver reports that and stops.

## Requirements

- Python 3.10+
- `requests`

## Install

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python main.py https://example.com/some-link
python main.py https://example.com/some-link --max-redirects 5 --timeout 12
python main.py https://example.com/some-link --json
```

The output includes the detected provider (when recognized), each ordinary redirect hop, the final URL, and a status such as `resolved`, `http_error`, or `human_action_required`.

## Add a provider

Add a hostname mapping in `resolver/providers.py`. Provider detection is informational; it does not imply that the provider's gate can or should be skipped.

## Safety notes

- Only inspect links you are authorized to access.
- The resolver rejects non-HTTP(S) schemes and private/local destinations.
- Redirects are checked one hop at a time.
- A provider page indicating a CAPTCHA, verification, login, or required human action is not automated.

## License

MIT
