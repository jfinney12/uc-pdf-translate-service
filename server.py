"""Stateless PDF-translation HTTP service.

Apps Script (running as Jeff, holding all the Drive/Sheets access) POSTs a shop PDF here;
this service detects the Comment cells, translates them (Claude, code-skip), places the
Spanish beside each, and returns the edited PDF. No Google access lives here.

POST /translate
  headers: X-Auth-Token: <shared secret>            (required; matches AUTH_TOKEN env)
           X-Anthropic-Key: sk-ant-...               (optional; enables real translation)
  body:    application/pdf bytes
  returns: application/pdf bytes (translated), plus X-Stats header (JSON counts)

GET /health -> "ok"
"""
import json
import os

from flask import Flask, Response, request

import process_pdf

app = Flask(__name__)
AUTH_TOKEN = os.environ.get("AUTH_TOKEN", "")


@app.get("/health")
def health():
    return "ok"


@app.post("/translate")
def translate():
    if AUTH_TOKEN and request.headers.get("X-Auth-Token") != AUTH_TOKEN:
        return Response("unauthorized", status=401)

    data = request.get_data()
    if not data:
        return Response("empty body", status=400)

    # Key may arrive per-request (header) or, preferably, from the service's own env
    # (set once in Render). Real translation runs whenever a key is available either way.
    key = request.headers.get("X-Anthropic-Key")
    if key:
        os.environ["ANTHROPIC_API_KEY"] = key
    backend = "claude" if os.environ.get("ANTHROPIC_API_KEY") else "stub"

    try:
        new_bytes, stats = process_pdf.process_bytes(data, backend=backend)
    except Exception as e:                     # never 500 silently — report the reason
        return Response(f"processing error: {e}", status=422)

    return Response(new_bytes, mimetype="application/pdf",
                    headers={"X-Stats": json.dumps(stats)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
