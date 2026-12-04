# Universal Link Resolver

A small Python CLI for identifying known link providers and following ordinary redirects.

## Supported provider detection

- LootLabs
- Linkvertise
- Work.ink
- Boost.ink
- Fluxus (flux.li, fluxteam.net, keysystem.fluxteam.net)

Provider detection is informational. Fluxus key-system pages are recognized and reported as checkpoints; the resolver does not bypass them or retrieve keys.

## Redirect handling

The resolver follows:
- Standard HTTP redirects (Location header)
- HTML meta-refresh redirects
- Explicit, statically written JavaScript navigation URLs (for example, a quoted window.location.href assignment)

It does not execute JavaScript or run a browser. Dynamic scripts, API token flows, and provider-specific checkpoint workflows are not automated.

## Safety boundary

This tool performs ordinary public HTTP inspection only. It does not complete ad missions, skip key-system checkpoints, defeat CAPTCHA/Turnstile, spoof browser/device signals, reuse private session tokens, or evade access controls. When a provider requires a human step, it reports that and stops.

## Requirements

- Python 3.10+
- requests

## Install

\`\`\`bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
\`\`\`

## Usage

\`\`\`bash
python main.py https://example.com/some-link
python main.py https://example.com/some-link --max-redirects 5 --timeout 12
python main.py https://example.com/some-link --json
\`\`\`

Statuses include resolved, http_error, human_action_required, and provider_checkpoint_required.
