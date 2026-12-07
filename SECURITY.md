# Security Policy

## Sensitive Files

The following files **must never** be committed to version control:

| Path | Contents | Risk |
|------|----------|------|
| `config/api_keys.json` | Gemini API key, plugin credentials | Full API access to Google Gemini and any configured plugins |
| `config/certs/` | TLS private key and certificate | Man-in-the-middle attack capability for the dashboard |
| `config/whatsapp_web/` | Linked WhatsApp session | Full WhatsApp account access |
| `**/token*.json` | Google OAuth tokens | Access to Gmail, Calendar, etc. |
| `**/client_secret*.json` | Google OAuth client secrets | Can forge new OAuth tokens |
| `*credentials*.json` | Any credential file | Depends on contents |
| `.env` / `.env.*` | Environment variables | Usually contains secrets |

All of these are listed in `.gitignore`. If you find any of them tracked in git, remove them immediately and rotate the exposed credentials.

## If You Accidentally Commit a Secret

1. **Rotate the credential immediately** -- do not wait.
2. Remove the file from tracking: `git rm --cached <file>`
3. Rewrite history to purge it: use `git filter-branch` or `git filter-repo`.
4. Force push the cleaned history.
5. The old commits remain in any clones made before the push; assume the secret was exposed.

## API Key Management

This project stores API keys in `config/api_keys.json`. On first run the application
will prompt you to enter your credentials. The file is gitignored by default.

To set up:

1. Copy the template (if present) or let the app create `config/api_keys.json` on first launch.
2. Fill in your own API keys.
3. Never commit this file. Never paste your keys into chat, issues, or logs.

## Reporting a Vulnerability

If you discover a security issue, please open a private issue on GitHub or contact
the maintainers directly. Do not disclose the vulnerability publicly until a fix
is available.
