# Security policy

## Supported versions

The latest released `krill-cli` version receives fixes.

## Credential handling

- `krill` treats browser cookies as credentials.
- Chrome cookie data is read locally and is not transmitted anywhere except
  the official Krill API.
- Cookies and derived keys are never intentionally logged.
- The fallback cookie file should have mode `0600`.
- Do not include real cookies in issues, screenshots, test fixtures, or commits.

The CLI is an unofficial client. Krill is not responsible for this project.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting for this repository. Do not open a
public issue containing credentials or exploitable account data.
