#!/usr/bin/env python3
"""Build /geo-agencies-compared/ from pages/geo-agencies-compared.json: the ranked list of GEO agencies, with
the 30-day measurement of 25 August to 24 September 2026 at the foot (#our-30-day-measurement).
Same page builder and fields as the answer pages, see tools/build_answers.py.
Run from the repo root: python3 tools/build_geo_compared.py.
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import _parts  # noqa: E402
import build_answers  # noqa: E402

page = json.load(io.open(os.path.join(ROOT, "pages/geo-agencies-compared.json"), encoding="utf-8"))
errs = build_answers.validate(page)
if errs:
    raise SystemExit("geo-agencies-compared:\n  " + "\n  ".join(errs))
html = build_answers.finish(page, build_answers.render(page))
cut = html.index("<body>")
head, body = html[:cut], html[cut:].replace(_parts.header("/guides/"), _parts.header("/geo-agencies-compared/"))

out = os.path.join(ROOT, "site/geo-agencies-compared/index.html")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w").write(head + body)
print("built site/geo-agencies-compared/index.html", len(head + body), "bytes")
