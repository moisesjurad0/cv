# ADR 0004: The documented CV is published only as encrypted data

- Status: Accepted
- Date: 2026-12-21

## Context

A third version of the CV, the one-page CV followed by supporting documents, should be shareable with one recipient at a time, but the repository and the site are public.

## Decision

The documents and the links are stored encrypted in `documentado/docs.enc` and `documentado/links.enc` (AES-256-GCM, a random 12-byte nonce, base64 text), written by `tools/cvdoc.py`. The master key is `CV_DOC_MASTER_KEY`, kept as a secret of the `github-pages` environment and read only by the `package` job. Each recipient gets `https://moisesjurad0.github.io/cv/d/<id>/#k=<key>`: the key is in the URL fragment, so it never reaches the server. Expired and revoked links are not generated, so their URLs return `404.html`, which shows a message and redirects to the one-page CV. The built page carries a Content-Security-Policy that forbids network access (`tools/tests/test_hardening.py`).

## Consequences

- Only `documentado/*.enc` is committed; `.gitignore` blocks plaintext documents and `.env` files.
- Whoever has a link has the key: revoke or let it expire to close it (`link revoke`, `vence`).
- Decryption in the browser is tested against the Python side (`tools/tests/test_cross_lang.py`, `webcrypto_decrypt.mjs`).

## Alternatives considered

None recorded in the repository.
