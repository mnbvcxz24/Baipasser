# Baipasser

A Windows-friendly Python CLI for inspecting public redirects and identifying supported link-provider checkpoints.

## How resolution works

Baipasser follows ordinary public HTTP redirects (Location), HTML meta-refresh redirects, literal JavaScript navigation, and ordinary browser-rendered navigation on unrecognized short links. It validates each destination before requesting it and reports the actual final URL only when navigation reaches a different, non-provider destination.

Supported provider domains are identified so a provider's own landing page is never falsely reported as a successful resolution. A loot-reward.com/t?cc=... URL is treated as a LootLabs provider page; Baipasser does not decode its checkpoint payload or extract a destination hidden behind the provider flow.

## Checkpoints and limitations

When a provider checkpoint is detected, interactive mode can open it in your browser. Complete any required steps yourself and paste the destination URL. Baipasser can then inspect ordinary redirects from that URL. It does not automate ads/offers, key-system steps, CAPTCHA/Turnstile, private session-token extraction, browser/device spoofing, or access-control evasion.

A page that stays on its original URL is reported as no_redirect_found, not resolved. Visible verification/login gates are reported as human_action_required. LootLabs destination pages that are ordinary directory listings may return directory_listing with candidate file URLs; Baipasser does not download files automatically.

## Requirements

- Python 3.10+
- requests
- playwright and Chromium for ordinary browser-rendered navigation

## Install

    py -3 -m pip install -r requirements.txt
    py -3 -m playwright install chromium

## Usage

    run.bat
    run.bat https://loot-reward.com/t?cc=...
    py -3 main.py https://example.com/some-link --json
    py -3 main.py https://example.com/some-link --no-interactive

Statuses include resolved, directory_listing, no_redirect_found, http_error, human_action_required, and provider_checkpoint_required.
