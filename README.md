# Baipasser

A Windows-friendly Python CLI for inspecting public redirects and identifying supported link providers.

## Launcher

Run `run.bat` on Windows to open the menu:
- **Resolve a link** starts an interactive resolver session.
- **About this tool** explains supported behavior and limitations.
- **Exit** closes the launcher.

You can also pass a URL directly:

```bat
run.bat https://example.com/some-link
```

## Recognized providers

Provider recognition is informational; it does not mean the provider can be automatically completed.

- LootLabs / Loot-link network, including `loot-reward.com` links using the `cc` query parameter
- Linkvertise
- Work.ink
- Lockr
- Boost.ink / MBoost
- Fluxus
- Rekonise
- Sub2Unlock / Sub2Get
- Platoboost / Platorelay
- SocialWolvez
- AdFoc.us / AdF.ly
- Cuty.io / Cety.io
- Shrinkme / AdShrink
- Paster.so

## Resolution behavior

Baipasser follows:
- Standard HTTP redirects (Location header)
- HTML meta-refresh redirects
- Explicit, statically written JavaScript navigation URLs
- Browser-rendered JavaScript navigation on unrecognized short links, using headless Chromium

For an unrecognized link that does not expose a destination in its HTTP response, Baipasser can render the page and observe where ordinary page navigation takes it. It does not click buttons, submit forms, interact with page controls, or solve challenges. Browser requests are restricted to public HTTP/HTTPS destinations. If the page stays on the submitted URL, the result is `no_redirect_found` rather than a false `resolved`.

A known provider returning its own page with HTTP 200 is **not** reported as successfully resolved. This includes LootLabs `loot-reward.com/t?cc=...` URLs. The result is marked `provider_checkpoint_required` when no ordinary destination redirect is exposed. Baipasser does not decode LootLabs checkpoint payloads to skip the provider flow or extract a gated destination. Complete any required steps yourself, then paste the destination URL into the manual handoff.

For visible verification/login gates, the result is `human_action_required`.

When a provider checkpoint is detected in interactive mode:
1. Baipasser offers to open the page in your default browser.
2. You complete any required steps yourself.
3. Paste the destination URL you reach.
4. Baipasser validates that URL and continues following ordinary redirects from it.

If a provider redirects to a different, non-provider destination and that page responds successfully, the resolver reports the destination as resolved while retaining the original provider name.

## Limitations and safety

Baipasser executes page JavaScript only inside the isolated headless Chromium inspection used for ordinary navigation on unrecognized domains. It does not click controls, submit forms, automate ads/offers, skip key-system checkpoints, defeat CAPTCHA/Turnstile, extract private session tokens, spoof browser/device signals, or evade access controls. Some providers render their destination only after browser-side scripts or manual steps; those links cannot be completed automatically by this resolver.

A page that stays on its original URL is reported as `no_redirect_found`, not `resolved`. A destination is reported as resolved only after an observed HTTP, static, or browser-rendered navigation to a different non-provider URL. Always review the final URL and hop history.

## Requirements

- Python 3.10+
- `requests`
- `playwright` and its Chromium browser (the Windows launcher installs Chromium)

## Install

```bat
py -3 -m pip install -r requirements.txt
```

## CLI options

```bat
py -3 main.py https://example.com/some-link
py -3 main.py https://example.com/some-link --max-redirects 5 --timeout 12
py -3 main.py https://example.com/some-link --json
py -3 main.py https://example.com/some-link --no-interactive
```

JSON mode never prompts for manual checkpoint input. Use `--no-interactive` to keep a normal terminal run non-interactive.

Statuses include `resolved`, `no_redirect_found`, `http_error`, `human_action_required`, and `provider_checkpoint_required`.
