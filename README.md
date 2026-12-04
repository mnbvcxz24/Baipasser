# Universal Link Resolver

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

## Provider detection

- LootLabs
- Linkvertise
- Work.ink
- Boost.ink
- Fluxus

Provider detection is informational. Fluxus key-system pages are identified as checkpoints.

## How the Fluxus manual handoff works

1. The resolver follows ordinary public redirects and identifies a Fluxus checkpoint.
2. In interactive mode, it offers to open that checkpoint in your default browser.
3. You complete the provider's steps yourself.
4. Paste the destination URL back into the command window.
5. The resolver validates that URL and continues following ordinary redirects from it.

The resolver does not complete offers, skip key-system steps, retrieve keys, defeat CAPTCHA/Turnstile, execute page JavaScript, spoof browser/device signals, reuse private session tokens, or evade access controls. If the provider does not expose a destination URL after your manual step, the resolver cannot continue automatically.

## Redirect handling

The resolver follows:
- Standard HTTP redirects (Location header)
- HTML meta-refresh redirects
- Explicit, statically written JavaScript navigation URLs

It does not execute JavaScript or automate dynamic API/token workflows.

## Requirements

- Python 3.10+
- `requests`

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

Statuses include `resolved`, `http_error`, `human_action_required`, and `provider_checkpoint_required`.
