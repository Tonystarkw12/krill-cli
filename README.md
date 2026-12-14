# krill-cli

[![CI](https://github.com/Tonystarkw12/krill-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Tonystarkw12/krill-cli/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Command-line balance and quota viewer for [Krill](https://www.krill-code.com).

On Linux, reads your Krill login state from Chrome automatically. No cookie
copying after the first Chrome login.

## Features

- Subscription quota progress bars, remaining balance, reset time, and expiry.
- `--json` for scripts.
- Automatic Chrome cookie reading on Linux.
- Environment-variable and cookie-file fallbacks.
- No PyPI release required; install directly from GitHub.

## Install

Requires Python 3.10 or newer.

```bash
pipx install git+https://github.com/Tonystarkw12/krill-cli.git
```

If the default branch has not been pushed yet, install the local checkout:

```bash
python -m pip install .
```

## Authenticate once in Chrome

1. Open Chrome and sign in at <https://www.krill-code.com/app>.
2. Keep using the normal Chrome profile (`~/.config/google-chrome/Default`).
3. Run:

```bash
krill --balance
```

The CLI reads Chrome's cookie database read-only and decrypts only the
`krill_jwt` and `_kfp` cookies for `krill-code.com`. Values stay in memory and
are never printed or written by the CLI.

Automatic updates have limits:

- Chrome must be able to refresh the Krill web session.
- The Linux login keyring must be unlocked when `krill` runs.
- A completely expired or revoked Krill session still requires signing in
  again in Chrome.
- Headless SSH/cron sessions may not have access to your session keyring.

Chrome 136+ changed how the default profile can be debugged. This tool reads
the cookie database instead of opening a remote-debugging port, so no special
Chrome launch flags are required.

## Usage

```bash
krill                 # same as --balance
krill --balance       # quota progress bars and credit balance
krill --json          # raw JSON from three API endpoints
krill --help
krill --version
```

Default credential order:

1. `KRILL_COOKIE` environment variable.
2. Chrome's Krill cookies.
3. `KRILL_COOKIE_FILE`, or `~/.config/krill/cookie`.

Select a source explicitly:

```bash
krill --cookie-source chrome
krill --cookie-source env
krill --cookie-source file
```

Useful environment variables:

| Variable | Purpose |
|---|---|
| `KRILL_COOKIE` | Full browser `Cookie` header value |
| `KRILL_COOKIE_FILE` | Override the fallback cookie file path |
| `KRILL_CHROME_COOKIE_DB` | Override Chrome's `Default/Cookies` path |
| `XDG_CONFIG_HOME` | Override the base Chrome config directory |
| `NO_COLOR` | Disable ANSI colors |

Manual fallback (normally unnecessary on Linux):

```bash
mkdir -p ~/.config/krill
printf '%s\n' 'krill_jwt=...; _kfp=...' > ~/.config/krill/cookie
chmod 600 ~/.config/krill/cookie
```

Never commit or share the cookie file. Cookies are credentials.

## API endpoints

- `/api/auth/me`
- `/api/credits`
- `/api/subscription`

The CLI only contacts the official `https://www.krill-code.com` origin and
refuses redirects that could forward credentials elsewhere. It is an
unofficial client; endpoint behavior may change.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[test]'
pytest
```

Tests use mocked API responses and synthetic cookies. Real credentials are not
required.

## Security

See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE).
