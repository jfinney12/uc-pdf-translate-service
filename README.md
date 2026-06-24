# uc-pdf-translate-service

Stateless HTTP service that translates the "Comment" cells of cabinet-shop assembly PDFs
to Spanish (leaving part codes & measurements verbatim) and writes the Spanish beside each
comment. Generic PDF logic only — no business data or credentials.

`POST /translate` (application/pdf in, translated application/pdf out).
Auth via `X-Auth-Token` header (matches `AUTH_TOKEN` env). Translation uses `ANTHROPIC_API_KEY`
from env when present, else a small offline stub.
