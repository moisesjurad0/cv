# The documented CV (private links)

A third version: the one-page CV followed by supporting documents, easy to print. It lives in this public repo but only
as encrypted data (`documentado/docs.enc`, `documentado/links.enc`, AES-256-GCM). Each recipient gets a secret link
`https://moisesjurad0.github.io/cv/d/<id>/#k=<key>`; the key is in the URL fragment, so it never reaches the server.

Put `CV_DOC_MASTER_KEY` (base64, 32 bytes) in the environment (or pass `--env-file`). Run everything as
`python -I tools/cvdoc.py ...`.

```
cvdoc.py doc add scan.png            # .html, .png/.jpg/.gif/.webp or .txt; images are embedded
cvdoc.py doc list | doc remove <id>
cvdoc.py link add --para "Acme HR" --comentario "interview 12-Jan" --vence 2027-02-01
cvdoc.py link list                   # para, comentario, vence, status and the full URL
cvdoc.py link revoke <id>
```

Commit only `documentado/*.enc`; keep plaintext documents out of the repo (`documentado/plain/` is ignored).
`vence` is inclusive, in Lima time (UTC-5). Expired and revoked links are simply not generated, so their URLs return
404, and `404.html` shows the message and redirects to the one-page CV after about 8 seconds. Run `link prune` to also
delete expired entries from `links.enc`.
