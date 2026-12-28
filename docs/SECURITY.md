# Security & Privacy Controls

- **Authentication:** `scrypt` salted password hashing, short-lived JWT access tokens + rotating opaque refresh tokens hashed with SHA-256 in DB, HTTP-only cookies, SameSite + CSRF token check.
- **Authorization:** Strict per-user ownership enforcement (`get_owned_bill`). Administrators receive privacy-preserving operational metrics only — never unrestricted access to private user bills.
- **Document Storage:** Private storage outside public web roots; short-lived HMAC signed URLs with `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff`.
- **Upload Safety:** Extension allow-list, magic-byte file signature check, PDF `/JavaScript` / `/Launch` heuristic rejection, executable signature rejection, size limit, SHA-256 duplicate detection.
- **SSRF Protection:** `is_safe_external_url()` blocks private/loopback/link-local/metadata hosts on outbound source sync and custom provider URLs.
- **Prompt Injection Defense:** Untrusted bill text and retrieved documents are isolated in `<untrusted_document>` tags; authoritative math is strictly deterministic Python `Decimal`.
- **Secrets & Logging:** Redacting log filter masks Bearer tokens, API keys, and passwords; raw invoice contents are never logged. API keys stored via admin panel are Fernet-encrypted.
- **External AI Consent:** Disabled by default; requires explicit account-level and per-bill opt-in.
- **PWA Safety:** Service worker explicitly bypasses `/api/*`, `/bills/*`, `/documents/*`, and `/report` routes.
