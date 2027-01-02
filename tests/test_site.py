"""
Every page, redirect, 410 and form endpoint of redaccel.com, through Flask's test client.

Written 2026-10-28 after the free audit form returned HTTP 500 on every submission for
20 days without anyone noticing. If a test here fails, the push is refused (pre-push
hook on the mini, GitHub Actions for everything else) and Render does not deploy.
"""
import glob
import json
import os
import re
import threading
import xml.etree.ElementTree as ET
from email import message_from_string
from urllib.parse import urlparse

import pytest

import redaccel_app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def _sitemap_paths():
    paths = []
    for f in sorted(glob.glob(os.path.join(SITE, "sitemap-*.xml"))):
        for loc in ET.parse(f).getroot().findall("sm:url/sm:loc", NS):
            paths.append(urlparse(loc.text.strip()).path or "/")
    return paths


def _index_paths():
    out = []
    for f in sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)):
        rel = os.path.relpath(os.path.dirname(f), SITE)
        if rel.startswith("functions"):
            continue
        out.append("/" if rel == "." else "/" + rel.replace(os.sep, "/") + "/")
    return out


SITEMAP_PATHS = _sitemap_paths()
INDEX_PATHS = _index_paths()


def test_sitemaps_are_not_empty():
    assert len(SITEMAP_PATHS) >= 20, SITEMAP_PATHS


def test_sitemap_index_lists_every_sitemap(client):
    root = ET.parse(os.path.join(SITE, "sitemap.xml")).getroot()
    listed = {urlparse(l.text).path for l in root.findall("sm:sitemap/sm:loc", NS)}
    on_disk = {"/" + os.path.basename(f) for f in glob.glob(os.path.join(SITE, "sitemap-*.xml"))}
    assert listed == on_disk
    for path in listed:
        assert client.get(path).status_code == 200, path


@pytest.mark.parametrize("path", SITEMAP_PATHS)
def test_sitemap_page_is_200(client, path):
    r = client.get(path)
    assert r.status_code == 200, f"{path} -> {r.status_code}"
    assert b"</html>" in r.data.lower()


@pytest.mark.parametrize("path", INDEX_PATHS)
def test_every_built_page_is_200(client, path):
    r = client.get(path)
    assert r.status_code == 200, f"{path} -> {r.status_code}"


@pytest.mark.parametrize("path", [
    "/robots.txt", "/llms.txt", "/llms-full.txt", "/sitemap.xml", "/search-index.json",
    "/favicon.svg", "/apple-touch-icon.png", "/assets/js/main.js",
])
def test_root_files_are_200(client, path):
    assert client.get(path).status_code == 200, path


def test_local_assets_referenced_by_pages_exist(client):
    """Every /assets/ or /static/ file a page links to must serve, or the page breaks."""
    missing = set()
    for path in INDEX_PATHS:
        html = client.get(path).get_data(as_text=True)
        for ref in re.findall(r'(?:src|href)="(/(?:assets|static)/[^"?#]+)', html):
            if client.get(ref).status_code != 200:
                missing.add(f"{ref} (on {path})")
    assert not missing, sorted(missing)


def test_audit_page_has_working_form(client):
    html = client.get("/free-ai-visibility-audit/").get_data(as_text=True)
    assert 'data-endpoint="/api/audit"' in html
    for field in ("brand", "website", "category", "competitors", "email"):
        assert f'name="{field}"' in html, field
    js = client.get("/assets/js/main.js").get_data(as_text=True)
    assert "audit-form[data-endpoint]" in js and "fetch(" in js


def test_unknown_page_is_404(client):
    r = client.get("/this-page-does-not-exist/")
    assert r.status_code == 404
    assert b"</html>" in r.data.lower()


@pytest.mark.parametrize("path", ["/functions/api/audit.js", "/../redaccel_app.py", "/..%2fredaccel_app.py"])
def test_private_files_are_not_served(client, path):
    r = client.get(path)
    assert r.status_code in (400, 404), f"{path} -> {r.status_code}"
    assert b"import" not in r.data


def test_directory_without_slash_redirects(client):
    r = client.get("/pricing")
    assert r.status_code == 301
    assert r.headers["Location"].endswith("/pricing/")


def test_verification_files_are_served(client):
    for f in os.listdir(os.path.join(ROOT, "static", "verification")):
        if f.endswith(".html"):
            assert client.get("/" + f).status_code == 200, f


# ---------------------------------------------------------------------------
# Redirects and 410s
# ---------------------------------------------------------------------------

def test_apex_redirects_to_www_keeping_path_and_query(client):
    r = client.get("/pricing/?utm_source=chatgpt.com", headers={"Host": "redaccel.com"})
    assert r.status_code == 301
    assert r.headers["Location"] == "https://www.redaccel.com/pricing/?utm_source=chatgpt.com"


def test_apex_redirect_respects_forwarded_host(client):
    r = client.get("/", headers={"X-Forwarded-Host": "redaccel.com"})
    assert r.status_code == 301
    assert r.headers["Location"] == "https://www.redaccel.com/"


def test_onrender_host_is_not_redirected(client):
    assert client.get("/", headers={"Host": "redaccel-site.onrender.com"}).status_code == 200


@pytest.mark.parametrize("old,new", sorted(redaccel_app.LEGACY_REDIRECTS.items()))
def test_legacy_redirects(client, old, new):
    r = client.get(old)
    assert r.status_code == 301, old
    assert r.headers["Location"].endswith(new)
    assert client.get(new).status_code == 200, f"redirect target {new} is not 200"


GONE_PATHS = sorted(getattr(redaccel_app, "GONE_PATHS", ()))
GONE_PREFIXES = tuple(getattr(redaccel_app, "GONE_PREFIXES", ()))


@pytest.mark.parametrize("path", GONE_PATHS + [p + "/" for p in GONE_PATHS])
def test_gone_pages_are_410(client, path):
    r = client.get(path)
    assert r.status_code == 410, path
    assert r.headers.get("X-Robots-Tag") == "noindex"


def test_gone_prefixes_are_410(client):
    for prefix in GONE_PREFIXES:
        r = client.get(prefix + "anything.png")
        assert r.status_code == 410, prefix


@pytest.mark.skipif("/case-studies/gpm-music-group" not in GONE_PATHS, reason="no 410s in this version")
def test_gone_check_is_case_insensitive(client):
    assert client.get("/Case-Studies/GPM-Music-Group/").status_code == 410


# ---------------------------------------------------------------------------
# /api/audit (the free AI visibility audit form)
# ---------------------------------------------------------------------------

VALID = {
    "brand": "Pearle",
    "website": "pearle.com",
    "category": "Plant-based caviar",
    "competitors": "Caviar Co, Ossetra",
    "email": "ash@example.com",
}


def _to_us(smtp):
    return [m for m in smtp.sent if m["to"] == "contact@redaccel.com"]


def test_audit_valid_submission_sends_one_mail(client, smtp):
    r = client.post("/api/audit", json=VALID)
    assert r.status_code == 200, r.data
    assert r.get_json() == {"ok": True}
    assert len(_to_us(smtp)) == 1
    mail = smtp.sent[0]
    assert mail["to"] == "contact@redaccel.com"
    assert "Subject: Audit request: Pearle (Plant-based caviar)" in mail["text"]
    assert "Reply-To: ash@example.com" in mail["text"]
    assert "https://pearle.com" in mail["text"]  # bare domain normalised


@pytest.mark.parametrize("website,expected", [
    ("pearle.com", "https://pearle.com"),
    ("https://www.Pearle.com/shop?x=1", "https://www.pearle.com/shop?x=1"),
    ("http://pearle.co.uk", "http://pearle.co.uk"),
    ("pearle.com:8080/", "https://pearle.com/"),
    ("not a domain", ""),
    ("pearle", ""),
    ("ftp://pearle.com", ""),
    ("", ""),
])
def test_normalise_website(website, expected):
    assert redaccel_app.normalise_website(website) == expected


@pytest.mark.parametrize("change", [
    {"brand": ""}, {"website": ""}, {"category": ""}, {"competitors": ""}, {"email": ""},
    {"email": "no-at-sign"}, {"website": "not a domain"}, {"website": "pearle"},
    {"brand": 123}, {"email": None},
])
def test_audit_invalid_submission_is_400_and_sends_nothing(client, smtp, change):
    r = client.post("/api/audit", json={**VALID, **change})
    assert r.status_code == 400, (change, r.data)
    assert "error" in r.get_json()
    assert smtp.sent == []


@pytest.mark.parametrize("kwargs", [
    {"data": "not json", "content_type": "text/plain"},
    {"data": "brand=x&email=y", "content_type": "application/x-www-form-urlencoded"},
    {"data": "{broken", "content_type": "application/json"},
    {"json": []},
    {},
])
def test_audit_bad_body_is_400_not_500(client, smtp, kwargs):
    r = client.post("/api/audit", **kwargs)
    assert r.status_code == 400, r.data
    assert smtp.sent == []


# Without JavaScript the browser posts the form itself (2026-10-28). It must get a real page
# back, never raw JSON, and the lead must arrive exactly like the JSON path.
@pytest.mark.parametrize("encoding", ["urlencoded", "multipart"])
def test_audit_plain_form_post_sends_one_mail_and_shows_a_page(client, smtp, encoding):
    if encoding == "urlencoded":
        r = client.post("/api/audit", data=VALID, content_type="application/x-www-form-urlencoded")
    else:
        r = client.post("/api/audit", data=VALID, content_type="multipart/form-data")
    assert r.status_code == 200, r.data
    assert r.mimetype == "text/html"
    html = r.get_data(as_text=True)
    assert "<title>Request received | Redaccel</title>" in html
    assert "within 48 hours" in html and 'class="site-header"' in html
    assert "This page does not exist" not in html
    assert len(_to_us(smtp)) == 1
    assert [m["to"] for m in smtp.sent][1:] == ["ash@example.com"]  # the confirmation, here too
    assert "Subject: Audit request: Pearle (Plant-based caviar)" in smtp.sent[0]["text"]
    assert "Reply-To: ash@example.com" in smtp.sent[0]["text"]


def test_audit_plain_form_post_missing_field_is_a_400_page(client, smtp):
    r = client.post("/api/audit", data={**VALID, "website": "pearle"})
    assert r.status_code == 400
    assert r.mimetype == "text/html"
    assert "/free-ai-visibility-audit/#request" in r.get_data(as_text=True)
    assert smtp.sent == []


def test_audit_plain_form_post_smtp_failure_is_a_503_page_with_mailto(client, smtp):
    smtp.fail_with = OSError("connection refused")
    r = client.post("/api/audit", data=VALID)
    assert r.status_code == 503
    assert r.mimetype == "text/html"
    assert "mailto:contact@redaccel.com" in r.get_data(as_text=True)


def test_audit_form_page_tags_match(client):
    html = client.get("/free-ai-visibility-audit/").get_data(as_text=True)
    assert 'method="post" action="/api/audit"' in html


def test_healthz_is_200_and_not_redirected(client):
    r = client.get("/healthz")
    assert r.status_code == 200 and r.get_data(as_text=True) == "ok"


def test_healthz_is_503_when_the_built_site_is_missing(client, monkeypatch):
    monkeypatch.setattr(redaccel_app, "HEALTH_FILES", ("does-not-exist.html",))
    assert client.get("/healthz").status_code == 503


def test_audit_smtp_failure_is_503_so_the_page_shows_the_mailto_fallback(client, smtp):
    smtp.fail_with = OSError("connection refused")
    r = client.post("/api/audit", json=VALID)
    assert r.status_code == 503
    assert smtp.sent == []


def test_audit_missing_mail_password_is_503(client, smtp, monkeypatch):
    monkeypatch.setenv("MAIL_PASSWORD", "")
    r = client.post("/api/audit", json=VALID)
    assert r.status_code == 503


def test_audit_logs_the_submission_before_anything_else(client, smtp, capsys):
    client.post("/api/audit", json=VALID)
    out = capsys.readouterr().out
    line = next(l for l in out.splitlines() if l.startswith("AUDIT_SUBMISSION "))
    assert json.loads(line.split(" ", 1)[1])["email"] == "ash@example.com"


def test_audit_get_is_not_a_server_error(client):
    assert client.get("/api/audit").status_code in (404, 405)


def test_long_fields_are_cut_not_crashed(client, smtp):
    r = client.post("/api/audit", json={**VALID, "competitors": "x" * 10000})
    assert r.status_code == 200
    assert "x" * 501 not in smtp.sent[0]["text"]


# ---------------------------------------------------------------------------
# The monitoring probe path on /api/audit
# ---------------------------------------------------------------------------

SECRET = "probe-secret-for-tests"


@pytest.fixture
def probe_secret(monkeypatch):
    monkeypatch.setenv("PROBE_SECRET", SECRET)
    return SECRET


def test_probe_dry_runs_everything_but_sends_nothing(client, smtp, probe_secret, capsys):
    r = client.post("/api/audit", json=VALID, headers={"X-Redaccel-Probe": probe_secret})
    assert r.status_code == 200, r.data
    assert r.get_json() == {"ok": True, "probe": "dry"}
    assert smtp.sent == []
    assert "AUDIT_SUBMISSION" not in capsys.readouterr().out


def test_probe_dry_still_validates(client, smtp, probe_secret):
    r = client.post("/api/audit", json={**VALID, "website": "nope"},
                    headers={"X-Redaccel-Probe": probe_secret})
    assert r.status_code == 400
    assert r.get_json()["probe"] == "dry"  # the probe checks its secret this way, mail-free
    assert smtp.sent == []


def test_validation_error_does_not_mention_probe_without_secret(client, smtp, probe_secret):
    r = client.post("/api/audit", json={}, headers={"X-Redaccel-Probe": "wrong"})
    assert r.status_code == 400 and "probe" not in r.get_json()


def test_probe_dry_reports_missing_mail_config(client, smtp, probe_secret, monkeypatch):
    monkeypatch.setenv("MAIL_PASSWORD", "")
    r = client.post("/api/audit", json=VALID, headers={"X-Redaccel-Probe": probe_secret})
    assert r.status_code == 503


def test_probe_send_marks_the_subject_test(client, smtp, probe_secret):
    r = client.post("/api/audit", json=VALID,
                    headers={"X-Redaccel-Probe": probe_secret, "X-Redaccel-Probe-Mode": "send"})
    assert r.status_code == 200
    assert len(smtp.sent) == 1
    assert "Subject: [TEST] Audit request: Pearle" in smtp.sent[0]["text"]
    assert smtp.sent[0]["to"] == "contact@redaccel.com"


@pytest.mark.parametrize("header", ["wrong", "", SECRET[:-1]])
def test_wrong_probe_secret_is_a_normal_submission(client, smtp, probe_secret, header):
    r = client.post("/api/audit", json=VALID, headers={"X-Redaccel-Probe": header})
    assert r.get_json() == {"ok": True}
    assert len(_to_us(smtp)) == 1
    assert "[TEST]" not in smtp.sent[0]["text"]


def test_probe_is_off_when_no_secret_is_configured(client, smtp, monkeypatch):
    monkeypatch.delenv("PROBE_SECRET", raising=False)
    r = client.post("/api/audit", json=VALID, headers={"X-Redaccel-Probe": ""})
    assert r.get_json() == {"ok": True}
    assert len(_to_us(smtp)) == 1


# ---------------------------------------------------------------------------
# The confirmation mail to the person who asked (26 Dec 2026)
# ---------------------------------------------------------------------------

def _confirmations(smtp):
    return [m for m in smtp.sent if m["to"] != "contact@redaccel.com"]


def _confirmation_log(capsys):
    return [json.loads(line.split(" ", 1)[1])["outcome"] for line in capsys.readouterr().out.splitlines()
            if line.startswith("AUDIT_CONFIRMATION ")]


def test_confirmation_goes_to_the_person_after_our_own_mail(client, smtp, capsys):
    assert client.post("/api/audit", json=VALID).status_code == 200
    assert [m["to"] for m in smtp.sent] == ["contact@redaccel.com", "ash@example.com"]
    mail = message_from_string(smtp.sent[1]["text"])
    assert smtp.sent[1]["from"] == "contact@redaccel.com"
    assert mail["From"] == "Redaccel <contact@redaccel.com>" and mail["To"] == "ash@example.com"
    assert mail["Subject"] == redaccel_app.CONFIRMATION_SUBJECT
    assert mail["Auto-Submitted"] == "auto-replied" and mail["Bcc"] is None
    assert "within 48 hours" in mail.get_payload(decode=True).decode()
    assert _confirmation_log(capsys) == ["sent"]


def test_confirmation_carries_nothing_a_visitor_typed(client, smtp):
    client.post("/api/audit", json={**VALID, "brand": "BUY-NOW cheap pills", "category": "click evil.example",
                                    "competitors": "http://evil.example", "website": "evil.example"})
    text = _confirmations(smtp)[0]["text"]
    assert "BUY-NOW" not in text and "evil.example" not in text


def test_confirmation_words_follow_the_house_rules():
    words = redaccel_app.CONFIRMATION_SUBJECT + redaccel_app.CONFIRMATION_TEXT
    assert words.isascii()  # no long dashes, no curly quotes
    assert "Larsen" not in words and "stuff" not in words


def test_no_page_says_we_send_no_automatic_mail():
    """The confirmation is one, so the two go live together and come off together."""
    files = [f for f in glob.glob(os.path.join(ROOT, "**", "*.*"), recursive=True)
             if f.endswith((".html", ".json", ".txt", ".js")) and os.sep + "node_modules" + os.sep not in f]
    assert len(files) > 100
    for f in files:
        text = open(f, encoding="utf-8", errors="replace").read()
        assert not re.search(r"auto-?\s?respond|no automat\w+ (e-?mail|mail|repl|messag)", text, re.I), f


@pytest.mark.parametrize("email", [
    "a@b", "a b@example.com", "a@example.com, c@example.com", "a@example.com\nBcc: c@example.com", "<a@example.com>",
    "a@example.com;c@example.com", "@example.com", "a@@example.com", "a@-example.com",
])
def test_no_confirmation_to_an_address_we_cannot_read(client, smtp, capsys, email):
    client.post("/api/audit", json={**VALID, "email": email})
    assert _confirmations(smtp) == []
    assert _confirmation_log(capsys) in (["not sent: address not readable"], [])  # [] when our own mail failed too


@pytest.mark.parametrize("email", ["o'neil@example.com", "first.last+audit@mail.example.co.uk", "A_B%c@ex-ample.io"])
def test_normal_addresses_get_one(client, smtp, email):
    client.post("/api/audit", json={**VALID, "email": email})
    assert [m["to"] for m in _confirmations(smtp)] == [email]


def test_ten_brands_from_one_address_give_one_confirmation_and_ten_mails_to_us(client, smtp, capsys):
    for n in range(10):
        client.post("/api/audit", json={**VALID, "brand": "Brand %d" % n, "email": "Ash@Example.com" if n else VALID["email"]})
    assert len(_to_us(smtp)) == 10 and len(_confirmations(smtp)) == 1
    assert _confirmation_log(capsys) == ["sent"] + ["not sent: had one within a day"] * 9


def test_confirmation_again_after_a_day(client, smtp, monkeypatch):
    client.post("/api/audit", json=VALID)
    later = redaccel_app.time.time() + redaccel_app.CONFIRM_AGAIN_S + 1
    monkeypatch.setattr(redaccel_app.time, "time", lambda: later)
    client.post("/api/audit", json=VALID)
    assert len(_confirmations(smtp)) == 2


def test_a_flood_gets_no_more_than_the_hourly_limit(client, smtp):
    for n in range(redaccel_app.CONFIRM_MAX_AN_HOUR + 5):
        client.post("/api/audit", json={**VALID, "email": "p%d@example.com" % n})
    assert len(_confirmations(smtp)) == redaccel_app.CONFIRM_MAX_AN_HOUR
    assert len(_to_us(smtp)) == redaccel_app.CONFIRM_MAX_AN_HOUR + 5  # every request still reaches us


# All nine requests the form's robots sent from 6 Nov 2026 to 2 Jan 2027: brand, category, competitors.
ROBOTS = [
    ("eQbbiolYLAFCjLcgUVg", "GVxaCxQOkUVbXfjPh", "cXDSmnNzllBnCueZ"),
    ("oGIKYAkhSyVVgnZLdeERMDcS", "seBrDlXNTNKrLPiNZC", "vSQzqbbBTDbOvjwepSr"),
    ("GgLgonpKAgzDkyNZB", "CWbehgJiflDOVnHYDrw", "mXURulJMxfrBoWNImUP"),
    ("tnNPNTdrRCiveFBbL", "TIzdqBpiNyaLbTbRw", "TLzPFsxxLZCtnPEmQI"),
    ("QbHVSZmmbAUBzSzqlTZMEG", "IjKNYMgzMGKYmbFUNYtdh", "afslpbslnolWxzBmPax"),
    ("TmsCXOFHgGYUcBTO", "KJMmHbDflCfNeuoxxtN", "QDQfHXBLvTmjpTqtXWGp"),
    ("FwNANUOfpyfXLHEq", "plXbjDEvSjkmoNGFdqcqzSvp", "OZbSVZwwaHmVOyMwDCdFWY"),
    ("xfoxYtTUJmbQDhadkIRi", "ydjizQBPOKGmYsWb", "AzoBcXoARrErwlWUKA"),
    ("hSPspvMbWytLadpKgrouiSU", "EoXGSYpLzlHqzUuCvuLqjXg", "DmIFhsKEuFZZtNGEO"),
]


@pytest.mark.parametrize("brand,category,competitors", ROBOTS)
def test_robots_send_no_mail_at_all_and_stay_in_the_log(client, smtp, capsys, brand, category, competitors):
    asked = {**VALID, "brand": brand, "category": category, "competitors": competitors}
    r, form = client.post("/api/audit", json=asked), client.post("/api/audit", data=asked)
    assert r.status_code == form.status_code == 200 and r.get_json() == {"ok": True}
    assert smtp.sent == []
    out = capsys.readouterr().out
    assert out.count("AUDIT_SUBMISSION ") == out.count("AUDIT_ROBOT ") == 2 and brand in out


@pytest.mark.parametrize("brand,category,competitors", [
    ("LineSpotting shop", "AI agent checkout for online shops", "Stripe Agentic Commerce Protocol"),
    ("PostBoxPing", "LoRaWAN smart mailbox sensors", "YoLink, Ring Mailbox Sensor, X-Sense"),
    ("anyseats", "Football Tickets", "Livefootballtickets, FTN"),
    ("WannerCashCowClub", "YouTube automation course", "Tube Mastery"),         # three capitals inside one word
    ("GgLgonpKAgzDkyNZB", "padel rackets", "Bullpadel, Nox"),                   # one odd answer is not a robot
    ("IKEA", "FURNITURE", "JYSK"),
    ("Erdman Inc", "Zachary", "Zachary"),
])
def test_people_with_odd_names_still_reach_us(client, smtp, brand, category, competitors):
    client.post("/api/audit", json={**VALID, "brand": brand, "category": category, "competitors": competitors})
    assert len(_to_us(smtp)) == 1 and len(_confirmations(smtp)) == 1


def test_no_confirmation_when_our_own_mail_failed(client, smtp, capsys):
    smtp.fail_with = OSError("connection refused")
    assert client.post("/api/audit", json=VALID).status_code == 503
    assert smtp.sent == [] and _confirmation_log(capsys) == []


def test_a_failed_confirmation_is_logged_never_shown_and_never_repeated(client, smtp, capsys, monkeypatch):
    real = redaccel_app._deliver

    def only_ours(msg, sender, recipient, cfg):
        if recipient != "contact@redaccel.com":
            raise OSError("550 blocked")
        real(msg, sender, recipient, cfg)
    monkeypatch.setattr(redaccel_app, "_deliver", only_ours)
    r = client.post("/api/audit", json=VALID)
    assert r.status_code == 200 and r.get_json() == {"ok": True}
    client.post("/api/audit", json=VALID)  # the server may have taken the first one before it hung up
    assert _confirmation_log(capsys) == ["failed: OSError", "not sent: had one within a day"]
    assert len(_to_us(smtp)) == 2


def test_failures_count_for_the_hourly_limit(client, smtp, capsys, monkeypatch):
    def hangs(to, *rest):
        raise OSError("timed out")
    monkeypatch.setattr(redaccel_app, "build_confirmation", hangs)
    for n in range(redaccel_app.CONFIRM_MAX_AN_HOUR + 3):
        client.post("/api/audit", json={**VALID, "email": "p%d@example.com" % n})
    assert _confirmation_log(capsys)[-4:] == ["failed: OSError"] + ["not sent: too many this hour"] * 3


def test_one_mailbox_written_in_many_ways_gets_one(client, smtp):
    for email in ("ash+1@example.com", "ash+2@example.com", "a.s.h@example.com", "ASH@example.com"):
        client.post("/api/audit", json={**VALID, "email": email})
    assert len(_confirmations(smtp)) == 1 and len(_to_us(smtp)) == 4


def test_no_more_than_the_daily_limit(client, smtp, capsys, monkeypatch):
    clock = [redaccel_app.time.time()]
    monkeypatch.setattr(redaccel_app.time, "time", lambda: clock[0])
    for n in range(redaccel_app.CONFIRM_MAX_A_DAY + 5):
        client.post("/api/audit", json={**VALID, "email": "p%d@example.com" % n})
        clock[0] += 600
    assert len(_confirmations(smtp)) == redaccel_app.CONFIRM_MAX_A_DAY
    assert _confirmation_log(capsys)[-1] == "not sent: too many today"


def test_probes_never_send_a_confirmation(client, smtp, probe_secret):
    for mode in ("dry", "send"):
        client.post("/api/audit", json=VALID, headers={"X-Redaccel-Probe": probe_secret, "X-Redaccel-Probe-Mode": mode})
    assert _confirmations(smtp) == []


def test_probe_dry_builds_the_confirmation_too(client, smtp, probe_secret, monkeypatch):
    monkeypatch.setattr(redaccel_app, "CONFIRMATION_TEXT", None)  # broken: the probe's next run must see it
    r = client.post("/api/audit", json=VALID, headers={"X-Redaccel-Probe": probe_secret})
    assert r.status_code == 500


def test_confirmation_runs_beside_the_answer(monkeypatch):
    done = threading.Event()
    redaccel_app._in_background(lambda x: done.set() if x == 1 else None, 1)
    assert done.wait(5)


def test_goodbye_that_fails_does_not_undo_a_mail_the_server_took(client, smtp, monkeypatch):
    def cut(self):
        raise OSError("connection reset")
    monkeypatch.setattr(smtp, "quit", cut)
    assert client.post("/api/audit", json=VALID).status_code == 200
    assert len(_to_us(smtp)) == 1


# ---------------------------------------------------------------------------
# /api/contact and /api/booking (older endpoints, no page posts to them today)
# ---------------------------------------------------------------------------

CONTACT = {"name": "Ash", "email": "ash@example.com", "company": "Pearle", "message": "Hi"}


def test_contact_valid(client, smtp):
    r = client.post("/api/contact", json=CONTACT)
    assert r.status_code == 200 and r.get_json()["success"] is True
    assert len(smtp.sent) == 1


@pytest.mark.parametrize("change", [{"name": ""}, {"email": ""}, {"message": ""}, {"email": "ash@nodot"}])
def test_contact_invalid_is_400(client, smtp, change):
    r = client.post("/api/contact", json={**CONTACT, **change})
    assert r.status_code == 400
    assert smtp.sent == []


def test_contact_smtp_failure_is_handled(client, smtp):
    smtp.fail_with = OSError("Connection refused")
    r = client.post("/api/contact", json=CONTACT)
    assert r.status_code == 500 and r.get_json()["success"] is False


BOOKING = {
    "lead": {"name": "Ash", "email": "ash@example.com", "business": "Pearle",
             "goals": "AI search", "found_us": "ChatGPT"},
    "calendly": {"event_uri": "https://api.calendly.com/scheduled_events/X",
                 "invitee_uri": "https://api.calendly.com/scheduled_events/X/invitees/Y"},
    "page_url": "https://www.redaccel.com/",
}


def test_booking_valid_without_calendly_token(client, smtp):
    r = client.post("/api/booking", json=BOOKING)
    assert r.status_code == 200 and r.get_json()["success"] is True
    assert "CALENDLY_API_TOKEN is not set" in smtp.sent[0]["text"]


def test_booking_enriches_from_calendly_when_token_set(client, smtp, monkeypatch):
    monkeypatch.setenv("CALENDLY_API_TOKEN", "t")

    class Resp:
        def __init__(self, payload):
            self.payload = payload

        def raise_for_status(self):
            pass

        def json(self):
            return {"resource": self.payload}

    def fake_get(url, headers=None, timeout=None):
        if "invitees" in url:
            return Resp({"name": "Ash", "email": "ash@example.com", "questions_and_answers": [
                {"question": "Site", "answer": "pearle.com"}]})
        return Resp({"name": "30 min", "start_time": "2026-10-29T13:00:00Z", "end_time": "2026-10-29T13:30:00Z"})

    monkeypatch.setattr(redaccel_app.requests, "get", fake_get)
    r = client.post("/api/booking", json=BOOKING)
    assert r.status_code == 200
    text = smtp.sent[0]["text"]
    assert "Start time: 2026-10-29T13:00:00Z" in text and "- Site: pearle.com" in text


def test_booking_survives_calendly_outage(client, smtp, monkeypatch):
    monkeypatch.setenv("CALENDLY_API_TOKEN", "t")

    def boom(*a, **kw):
        raise OSError("calendly down")

    monkeypatch.setattr(redaccel_app.requests, "get", boom)
    r = client.post("/api/booking", json=BOOKING)
    assert r.status_code == 200
    assert len(smtp.sent) == 1


@pytest.mark.parametrize("field", ["name", "email", "business", "goals", "found_us"])
def test_booking_missing_field_is_400(client, smtp, field):
    body = json.loads(json.dumps(BOOKING))
    body["lead"][field] = ""
    r = client.post("/api/booking", json=body)
    assert r.status_code == 400
    assert smtp.sent == []


# ---------------------------------------------------------------------------
# Black Week 2026: the offer page, its end date and the source tag
# ---------------------------------------------------------------------------

def _visible(html, which):
    """True when the open or closed block of the offer page is not hidden."""
    return ('<div data-bw="%s">' % which) in html


def test_black_week_page_is_noindex_and_the_old_offer_is_out(client):
    r = client.get("/black-week/")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert r.headers["X-Robots-Tag"] == "noindex"
    assert 'name="robots" content="noindex' in html
    assert _visible(html, "closed") and "30% off" not in html and "data-bw=\"open\"" not in html


def test_black_week_page_says_closed_after_the_end(client, monkeypatch):
    from datetime import datetime, timezone
    monkeypatch.setattr(redaccel_app, "BLACK_WEEK_END", datetime(2000, 1, 1, tzinfo=timezone.utc))
    html = client.get("/black-week/").get_data(as_text=True)
    assert _visible(html, "closed") and not _visible(html, "open")
    assert "<title>The Black Week offer has closed | Redaccel</title>" in html


def test_black_week_ends_at_midnight_lisbon_after_30_november():
    from datetime import datetime, timezone
    assert redaccel_app.BLACK_WEEK_END == datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    js = open(os.path.join(SITE, "assets", "js", "main.js"), encoding="utf-8").read()
    assert "Date.UTC(2026, 10, 23, 0, 0, 0)" in js and "Date.UTC(2026, 11, 1, 0, 0, 0)" in js


def test_black_week_page_has_no_price_and_stays_out_of_the_sitemap_and_llms():
    html = open(os.path.join(SITE, "black-week", "index.html"), encoding="utf-8").read()
    assert "$" not in html and "USD" not in html and "\u20ac" not in html
    assert "/black-week/" not in SITEMAP_PATHS
    for name in ("llms.txt", "llms-full.txt", "search-index.json"):
        assert "black-week" not in open(os.path.join(SITE, name), encoding="utf-8").read()


def test_black_week_without_slash_redirects(client):
    r = client.get("/black-week")
    assert r.status_code == 301 and r.headers["Location"].endswith("/black-week/")


def test_audit_accepts_a_source_tag_and_logs_it(client, smtp, capsys):
    r = client.post("/api/audit", json=dict(VALID, source="black-week"))
    assert r.status_code == 200
    assert len(_to_us(smtp)) == 1
    assert '"source": "black-week"' in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Anonymous case studies (2026-12-03)
# ---------------------------------------------------------------------------

# Clients that have not agreed to be named must not be recognisable anywhere on the site:
# no name, place, product, community or keyword. This repo is public, so the words themselves
# are not written here; these are the first 16 hex characters of the SHA-256 of each lowercase
# word or two-word phrase. The list of words is kept outside this repo.
WITHHELD = {
    "0720f20c6fb56d2b",
    "0a76cd1bb0a67576",
    "0dd94d6a445e44a0",
    "10100498111fd883",
    "1eb833ba2b3aa981",
    "238b42aeff7d81f6",
    "23f561a4f294eeb0",
    "276d27d38b6d901a",
    "386889a66f765f73",
    "46d37c056327a243",
    "49b2fcad93a4c1db",
    "52a76477eb951baf",
    "6a608aed385487b5",
    "7b0aaacd69a8b83a",
    "7d07d26eb6a64e3a",
    "856f08f94e331687",
    "903353f0a10e6438",
    "b23526ea030a08b2",
    "ca590abf7f66ddad",
    "d049eb8ab4592d9e",
    "d18aa7ecef60ad24",
    "d444e415360d9c54",
    "d516dbecbf6a8cb4",
    "e5512b90384f5d5c",
}
ANON_CASES = ("content-creator-software", "online-course-business", "restaurant-in-europe",
              "shipping-service-business")


def _text_files():
    for root, _dirs, names in os.walk(SITE):
        for n in names:
            if n.endswith((".html", ".txt", ".json", ".xml", ".js", ".css", ".svg", ".webmanifest")):
                yield os.path.join(root, n)


def test_no_withheld_client_word_anywhere_on_the_site():
    import hashlib

    def h(w):
        return hashlib.sha256(w.encode("utf-8")).hexdigest()[:16]

    hits = []
    for f in _text_files():
        words = re.findall(r"[^\W_]+", open(f, encoding="utf-8", errors="ignore").read().lower())
        seen = set(words) | {a + " " + b for a, b in zip(words, words[1:])}
        hits += [(os.path.relpath(f, SITE), w) for w in seen if h(w) in WITHHELD]
        for part in os.path.relpath(f, SITE).lower().replace("\\", "/").split("/"):
            for w in re.findall(r"[^\W_]+", part):
                if h(w) in WITHHELD:
                    hits.append((os.path.relpath(f, SITE), "path"))
    assert not hits, hits


@pytest.mark.parametrize("slug", ANON_CASES)
def test_anonymous_case_pages_are_served_listed_and_linked(client, slug):
    path = "/case-studies/%s/" % slug
    assert client.get(path).status_code == 200
    assert path in SITEMAP_PATHS
    for page in ("case-studies/index.html", "index.html", "about/index.html"):
        assert 'href="%s"' % path in open(os.path.join(SITE, page), encoding="utf-8").read(), page
    html = open(os.path.join(SITE, "case-studies", slug, "index.html"), encoding="utf-8").read()
    assert "\u2014" not in html and "\u2013" not in html
    assert "<img" not in html.split("<main", 1)[1].split("</main>", 1)[0]


def test_restaurant_case_states_before_and_after_only():
    # Johan, 2026-12-03: a relative percent printed beside two percentages reads as bad arithmetic.
    for page in ("case-studies/restaurant-in-europe/index.html", "case-studies/index.html", "index.html",
                 "about/index.html", "llms.txt", "llms-full.txt"):
        text = open(os.path.join(SITE, page), encoding="utf-8").read()
        assert "26%" not in text and "26 percent" not in text, page
    html = open(os.path.join(SITE, "case-studies", "restaurant-in-europe", "index.html"), encoding="utf-8").read()
    assert "1 of 8" in html and "39 of 67" in html

