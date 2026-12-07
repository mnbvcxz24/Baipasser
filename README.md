# Baipasser

A Windows-friendly Python CLI for inspecting public redirects and extracting supported LootLabs destination URLs.

## LootLabs destination decoding

For `https://loot-reward.com/t?cc=...` links, Baipasser now follows the public-data approach used by the referenced project:

1. URL-decode and Base64-decode the `cc` parameter, including its double-encoded JSON form.
2. Read the `link` destination from the JSON payload.
3. Validate the extracted URL as a public HTTP/HTTPS destination.
4. Request the destination and follow ordinary HTTP redirects.
5. If it is a directory listing, display candidate files and detected MIME types.

Baipasser reports direct file URLs and directory candidates; it does not automatically download arbitrary files. This keeps the resolver focused on identifying the destination rather than silently saving executable or other files.

## Other providers

Other recognized providers remain supported by ordinary redirect inspection. Baipasser follows HTTP Location redirects, HTML meta-refresh, literal JavaScript navigation, and browser-rendered navigation on unrecognized short links.

A known provider that returns its own HTTP 200 landing page is not marked resolved. It is classified as `provider_checkpoint_required`. Visible verification/login gates are classified as `human_action_required`.

## Manual checkpoints and limitations

When a provider checkpoint is detected, interactive mode can open it in your browser. Complete any required steps yourself and paste the destination URL. Baipasser does not automate ads/offers, key-system steps, CAPTCHA/Turnstile, private session-token extraction, browser/device spoofing, or access-control evasion.

A page that stays on its original URL is reported as `no_redirect_found`, not `resolved`. LootLabs directory pages return `directory_listing` with candidate file URLs. JSON output includes the same candidate list.

## Requirements

- Python 3.10+
- `requests`
- `playwright` and Chromium for ordinary browser-rendered navigation

## Install

```bat
py -3 -m pip install -r requirements.txt
py -3 -m playwright install chromium
```

## Usage

```bat
run.bat
run.bat https://loot-reward.com/t?cc=...
py -3 main.py https://loot-reward.com/t?cc=... --json
py -3 main.py https://example.com/some-link --no-interactive
```

Statuses include `resolved`, `directory_listing`, `no_redirect_found`, `http_error`, `human_action_required`, and `provider_checkpoint_required`.
