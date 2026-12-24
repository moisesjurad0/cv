# Security Policy

## Scope

This repository is a Jekyll site (data, templates, styles) plus two Python tools. It also holds, as encrypted data only, the documents of the private "documented CV" (`documentado/docs.enc`, `documentado/links.enc`). Security reports are welcome, for example:

- A way to read a documented CV, or its key, without a valid link.
- A flaw in `tools/cvdoc.py` or in the viewer (`tools/viewer.js`) that weakens the encryption, the expiry or the revocation of links.
- A plaintext document, key, token or personal data committed by mistake.
- A page that loads something it should not, or lets a script run where the Content-Security-Policy forbids it.

## Reporting a vulnerability

Please **do not open a public issue** for sensitive reports. Use GitHub's private vulnerability reporting: the **Security** tab of this repository, then **Report a vulnerability**.

**Never publish a key.** If you find a secret link or a master key anywhere public, report it privately and do not share it, even to prove the problem. The master key is `CV_DOC_MASTER_KEY`; the fix for a leaked key is to rotate it and revoke the links.

You can expect an acknowledgement within 7 days.

## Supported versions

Only the latest version of the `main` branch receives fixes.
