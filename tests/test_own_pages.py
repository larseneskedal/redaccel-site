"""Pages that set their own list, button or section (tools/build_answers.py, finish())."""
import glob
import io
import json
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(os.path.join(ROOT, "answers", "*.json")) + glob.glob(os.path.join(ROOT, "pages", "*.json")))


@pytest.mark.parametrize("path", FILES, ids=[os.path.basename(p)[:-5] for p in FILES])
def test_page_says_what_its_file_says(path):
    a = json.load(io.open(path, encoding="utf-8"))
    html = io.open(os.path.join(ROOT, "site", a["slug"], "index.html"), encoding="utf-8").read()
    data = "".join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S))
    assert ('"ItemList"' in data) == bool(a.get("list"))
    if a.get("list"):
        block = next(g for g in json.loads(data)["@graph"] if g["@type"] == "ItemList")
        assert [(i["position"], i["name"]) for i in block["itemListElement"]] == list(enumerate(a["list"], 1))
        shown = next(re.findall(r"<li><strong>(.*?)(?::[^<]*)?</strong>", ol) for ol in re.findall(r"<ol[^>]*>.*?</ol>", html, re.S)
                     if a["list"][1] in ol)
        assert shown == a["list"], "the list for search engines is not the list on the page"
    for key in ("cta_line", "foot_html"):
        assert not a.get(key) or html.count(a[key]) == 1, key
    if a.get("cta_button"):
        big = re.findall(r'<a class="btn btn-primary btn-lg"[^>]*>(.*?)</a>', html, re.S)
        assert [b for b in big if b.startswith(a["cta_button"])], "the page lost its own button"
