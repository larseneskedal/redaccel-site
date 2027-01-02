"""
Flask web application for the Redaccel marketing website.
"""
from flask import Flask, render_template, request, jsonify, abort, redirect, send_from_directory, make_response
import socket
import os
import re
import hmac
import json
import smtplib
import threading
import time
from datetime import datetime, timezone
import requests
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from jinja2 import TemplateNotFound
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Local dev quality-of-life: don't aggressively cache templates/static.
# IMPORTANT: keep this scoped to local dev only (Render/gunicorn should keep defaults).
_is_local_dev = os.getenv("FLASK_ENV") == "development" or os.getenv("DEBUG") == "True"
if _is_local_dev:
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
    try:
        app.jinja_env.auto_reload = True
    except Exception:
        # If Jinja env isn't ready for some reason, fail open.
        pass


@app.route("/<filename>.html")
def serve_verification_file(filename: str):
    """
    Serve third-party HTML verification files from `static/verification/` at the site root.

    Many providers require a file like `abc123.html` to be accessible at:
    https://www.example.com/abc123.html
    """
    safe = (filename or "").strip()
    if "/" in safe or "\\" in safe or ".." in safe:
        abort(404)

    verification_dir = os.path.join(app.static_folder or "static", "verification")
    requested = f"{safe}.html"
    file_path = os.path.join(verification_dir, requested)
    if not os.path.isfile(file_path):
        # Not a verification file — fall through to the static site (e.g. /404.html)
        return _serve_site_path(requested)

    return send_from_directory(verification_dir, requested)


def _request_host():
    """Host the client used (respects X-Forwarded-Host behind Render/proxies)."""
    raw = request.headers.get("X-Forwarded-Host") or request.host or ""
    # Can be "host" or "host:port" or "host1, host2" (proxies)
    host = raw.split(",")[0].strip().lower().split(":")[0]
    return host


@app.before_request
def redirect_apex_to_www():
    """Redirect redaccel.com to https://www.redaccel.com so one canonical host is used."""
    host = _request_host()
    if host != "redaccel.com":
        return None
    path = request.path or "/"
    qs = request.query_string
    url = f"https://www.redaccel.com{path}"
    if qs:
        url += "?" + qs.decode()
    return redirect(url, code=301)


def get_local_ip():
    """Get the local IP address for external access."""
    try:
        # Connect to a remote address to get local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"


# ---------------------------------------------------------------------------
# The site is now the static GEO build in `site/`. Flask serves it directly so
# the existing Render service (gunicorn redaccel_app:app) needs no config
# changes. Old URLs from the previous template-based site 301 to their closest
# equivalents so inbound links and search equity carry over.
# ---------------------------------------------------------------------------

SITE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")

LEGACY_REDIRECTS = {
    "/blog/how-llms-are-changing-seo": "/geo-vs-seo/",
    "/blog/optimizing-for-ai-search": "/what-is-geo/",
    "/blog/reddit-traffic-potential": "/reddit-marketing-2026/",
    "/blog/reddit-psychology": "/reddit-marketing-2026/",
    "/blog/why-reddit-posts-rank-quickly": "/reddit-marketing-2026/",
    "/blog/case-study-90-days": "/about/",
    "/case-studies/creator-management-platform": "/case-studies/content-creator-software/",
    # 2026-11-21: this page answered the same question as /reddit-marketing-2026/ (same h1) and
    # split its Google ranking and AI citations. One URL per question.
    "/is-reddit-marketing-worth-it-2026": "/reddit-marketing-2026/",
}


# Pages taken down for good. 410 Gone (not a redirect) tells search engines and AI crawlers
# to drop the URL. 2026-10-25: a former client asked to be removed from the site.
GONE_PATHS = {
    "/case-studies/gpm-music-group",
}
GONE_PREFIXES = (
    "/static/img/case-studies/gpm/",
)


@app.before_request
def gone_pages():
    path = "/" + (request.path or "/").strip("/").lower()
    if path in GONE_PATHS or (path + "/").startswith(GONE_PREFIXES):
        return send_from_directory(SITE_DIR, "404.html"), 410, {"X-Robots-Tag": "noindex"}
    return None


def _serve_site_path(path: str):
    """Serve a file or directory index from the static site build in `site/`."""
    clean = (path or "").strip("/")
    if clean.startswith("functions"):
        abort(404)  # Cloudflare-only backend code; never serve it as content
    if not clean:
        return send_from_directory(SITE_DIR, "index.html")
    candidate = os.path.normpath(os.path.join(SITE_DIR, clean))
    if not candidate.startswith(SITE_DIR):
        abort(404)
    if os.path.isfile(candidate):
        return send_from_directory(SITE_DIR, clean)
    if os.path.isfile(os.path.join(candidate, "index.html")):
        if not (request.path or "").endswith("/"):
            return redirect(request.path + "/", code=301)
        return send_from_directory(SITE_DIR, clean + "/index.html")
    return send_from_directory(SITE_DIR, "404.html"), 404


# Render's health check (service setting healthCheckPath). A deploy whose app cannot start
# or lost the built site never answers 200 here, so Render keeps the old version live.
HEALTH_FILES = ("index.html", "404.html", "free-ai-visibility-audit/index.html")


@app.route("/healthz")
def healthz():
    missing = [f for f in HEALTH_FILES if not os.path.isfile(os.path.join(SITE_DIR, f))]
    body, code = ("missing: " + ", ".join(missing), 503) if missing else ("ok", 200)
    return body, code, {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store",
                        "X-Robots-Tag": "noindex"}


@app.route("/")
def index():
    return _serve_site_path("")


# Black Week 2026 (Johan, 21 Nov 2026): 30% off a three-month retainer for new clients,
# Monday 23 to Monday 30 November, Lisbon time (Lisbon is on UTC in late November). The strip
# on every page is added by site/assets/js/main.js inside the same window. From 1 December
# the offer page is served in its closed state, so nothing has to be deployed to end it.
BLACK_WEEK_END = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)


def _black_week_page():
    with open(os.path.join(SITE_DIR, "black-week", "index.html"), encoding="utf-8") as f:
        html = f.read()
    if datetime.now(timezone.utc) >= BLACK_WEEK_END:
        html = html.replace('<div data-bw="open">', '<div data-bw="open" hidden>', 1)
        html = html.replace('<div data-bw="closed" hidden>', '<div data-bw="closed">', 1)
        html = re.sub(r"<title>.*?</title>", "<title>The Black Week offer has closed | Redaccel</title>",
                      html, count=1, flags=re.S)
    resp = make_response(html)
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    resp.headers["Cache-Control"] = "no-cache"
    resp.headers["X-Robots-Tag"] = "noindex"  # a dated offer: never a page the engines quote
    return resp


@app.route("/<path:path>")
def site_page(path: str):
    target = LEGACY_REDIRECTS.get("/" + path.strip("/"))
    if target:
        return redirect(target, code=301)
    if path.strip("/") == "black-week" and (request.path or "").endswith("/"):
        return _black_week_page()
    return _serve_site_path(path)


def normalise_website(raw: str) -> str:
    """Bare domain or URL in, full https URL out; empty string when it is not a domain."""
    v = (raw or "").strip()
    if not v or re.search(r"\s", v):
        return ""
    if not re.match(r"^[a-z][a-z0-9+.-]*://", v, re.I):
        v = "https://" + v.lstrip("/")
    m = re.match(r"^(https?)://([^/?#]+)(.*)$", v, re.I | re.S)
    if not m:
        return ""
    host = re.sub(r":\d+$", "", m.group(2).lower())
    if not re.match(r"^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z0-9-]{2,}$", host):
        return ""
    return m.group(1).lower() + "://" + host + m.group(3)


def _probe_mode() -> Optional[str]:
    """
    "dry" or "send" when the request carries the monitoring probe's secret header, else None.

    The mini's site probe (redaccel/agents/ops/health/site_probe.py) uses this to run the
    audit form end to end every 15 minutes without mailing anyone: "dry" runs validation and
    builds the mail but skips SMTP, "send" really sends it to contact@redaccel.com with
    [TEST] in the subject. The secret lives in the PROBE_SECRET env var on Render only.
    """
    secret = os.getenv("PROBE_SECRET", "")
    given = request.headers.get("X-Redaccel-Probe", "")
    if not secret or not given or not hmac.compare_digest(secret, given):
        return None
    return "send" if request.headers.get("X-Redaccel-Probe-Mode") == "send" else "dry"


FORM_MIMETYPES = ("application/x-www-form-urlencoded", "multipart/form-data")

# What a visitor without JavaScript sees after the plain form post. Same wording as the
# page's own script (site/assets/js/main.js) so both paths say the same thing.
_FORM_PAGES = {
    200: ("Request received", "Received. Your audit will be in your inbox within 48 hours.",
          '<a class="btn btn-primary btn-lg" href="/">Home</a>'),
    400: ("Check the form", "All fields are required (website must look like yourcompany.com).",
          '<a class="btn btn-primary btn-lg" href="/free-ai-visibility-audit/#request">Back to the form</a>'),
    503: ("The form is not responding right now",
          'Email the same details to <a href="mailto:contact@redaccel.com?subject=Free%20AI%20visibility%20audit">'
          'contact@redaccel.com</a> and we will run the audit from there.',
          '<a class="btn btn-primary btn-lg" href="mailto:contact@redaccel.com?subject=Free%20AI%20visibility%20audit">'
          'Email contact@redaccel.com</a>'),
}


def _form_result_page(status: int):
    """A full site page (the 404 page's shell) answering a no-JavaScript form post."""
    title, lede, action = _FORM_PAGES[status]
    with open(os.path.join(SITE_DIR, "404.html"), encoding="utf-8") as f:
        shell = f.read()
    main = ('<main id="main">\n  <section class="notfound">\n    <div class="shell">\n'
            f'      <h1>{title}</h1>\n      <p class="lede">{lede}</p>\n'
            f'      <div class="hero-actions">\n        {action}\n      </div>\n'
            '    </div>\n  </section>\n</main>')
    shell = re.sub(r'<main id="main">.*?</main>', lambda _m: main, shell, count=1, flags=re.S)
    shell = re.sub(r"<title>.*?</title>", lambda _m: f"<title>{title} | Redaccel</title>", shell, count=1, flags=re.S)
    resp = make_response(shell, status)
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/api/audit", methods=["POST"])
def audit_request():
    """Handle free AI visibility audit requests from the new site's form.

    The page's script posts JSON and gets JSON back. Without JavaScript the browser posts the
    form itself (urlencoded or multipart) and gets a full HTML page back, same outcome."""
    as_form = request.mimetype in FORM_MIMETYPES
    data = request.form.to_dict() if as_form else (request.get_json(silent=True) or {})
    if not isinstance(data, dict):
        data = {}
    probe = _probe_mode()
    if not probe:
        # Written before anything can fail, so a lead is still in the Render logs if the
        # rest of this handler ever crashes again (8 to 28 Oct 2026 every submission did).
        print("AUDIT_SUBMISSION " + json.dumps({k: str(v)[:300] for k, v in data.items()}), flush=True)

    def clean(key: str) -> str:
        value = data.get(key)
        return value.strip()[:500] if isinstance(value, str) else ""

    brand = clean("brand")
    website = normalise_website(clean("website"))
    category = clean("category")
    competitors = clean("competitors")
    email = clean("email")

    if not all([brand, website, category, competitors, email]) or "@" not in email:
        if as_form and not probe:
            return _form_result_page(400)
        answer = {"error": "All fields are required (website must look like yourcompany.com)"}
        if probe:
            answer["probe"] = probe  # lets the probe confirm its secret before it sends anything
        return jsonify(answer), 400

    body = "\n".join([
        "New free AI visibility audit request",
        "",
        f"Brand:       {brand}",
        f"Website:     {website}",
        f"Category:    {category}",
        f"Competitors: {competitors}",
        f"Reply to:    {email}",
        "",
        "The 48-hour clock starts now.",
    ])
    if not probe and _filled_in_by_robot(brand, category, competitors):
        # No mail to us and none to the address. The answer is the usual one, so the robot learns nothing,
        # and the whole request stays in the log line above.
        print("AUDIT_ROBOT " + json.dumps({"brand": brand[:80], "email": email[:300]}), flush=True)
        return _form_result_page(200) if as_form else jsonify({"ok": True})
    subject = f"Audit request: {brand} ({category})"
    if probe == "dry":
        build_message(email, subject, body)
        build_confirmation(email)
        if not _mail_config()["password"]:
            return jsonify({"error": "Email delivery not configured"}), 503
        return jsonify({"ok": True, "probe": "dry"})
    if probe == "send":
        subject = "[TEST] " + subject
    ok, error = send_email(email, subject, body)
    if ok and not probe:
        _in_background(send_confirmation, email)
    if as_form and not probe:
        return _form_result_page(200 if ok else 503)
    if not ok:
        # 503 makes the site's JS show the mailto fallback, so no lead is lost.
        return jsonify({"error": error or "Email delivery not configured"}), 503
    return jsonify({"ok": True, "probe": probe} if probe else {"ok": True})


RECIPIENT_EMAIL = 'contact@redaccel.com'


def _mail_config() -> dict:
    """Email configuration from the environment (defaults to Hostinger SMTP)."""
    username = os.getenv('MAIL_USERNAME', 'contact@redaccel.com')
    return {
        "server": os.getenv('MAIL_SERVER', 'smtp.hostinger.com'),
        "port": int(os.getenv('MAIL_PORT', 465)),
        "username": username,
        "password": os.getenv('MAIL_PASSWORD', ''),
        "sender": os.getenv('MAIL_DEFAULT_SENDER', username or 'contact@redaccel.com'),
    }


def build_message(reply_to_email: str, subject: str, email_body: str) -> MIMEMultipart:
    """The mail every form sends to contact@redaccel.com."""
    msg = MIMEMultipart()
    msg['From'] = _mail_config()["sender"]
    msg['To'] = RECIPIENT_EMAIL
    if reply_to_email:
        msg['Reply-To'] = reply_to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(email_body, 'plain'))
    return msg


SMTP_TIMEOUT_S = 20  # for each step: a mail server that says nothing fails before gunicorn stops the request at 30 s


def _deliver(msg, sender: str, recipient: str, cfg: dict) -> None:
    """Hand one mail to the mail server; raises when the server does not take it."""
    if cfg["port"] == 465:
        server = smtplib.SMTP_SSL(cfg["server"], cfg["port"], timeout=SMTP_TIMEOUT_S)
    else:
        server = smtplib.SMTP(cfg["server"], cfg["port"], timeout=SMTP_TIMEOUT_S)
        server.starttls()
    server.login(cfg["username"], cfg["password"])
    server.sendmail(sender, recipient, msg.as_string())
    try:
        server.quit()
    except (OSError, smtplib.SMTPException):
        pass  # the server took the mail; how the goodbye went does not matter


# The mail the person who asked gets right after the form (26 Dec 2026). Nothing a visitor typed
# goes into it, so nobody can use the form to send words of their own to a stranger.
CONFIRMATION_SUBJECT = "We have your audit request"
CONFIRMATION_TEXT = """Hi,

Thanks for asking for a free AI visibility audit. We have your request, and the audit will be in your inbox within 48 hours.

It shows which AI engines mention you, which mention your competitors instead, and the exact pages those answers come from.

We also walk you through it in 20 minutes. Pick a time here: https://calendly.com/redaccel/ai-visibility-audit-walkthrough

If you want to add anything, just reply to this mail.

Johan
Co-founder, Redaccel
redaccel.com
"""
CONFIRM_AGAIN_S = 24 * 3600   # one per address a day, however many brands somebody sends in
CONFIRM_MAX_AN_HOUR = 20      # a robot on the form must not turn into a mail cannon
CONFIRM_MAX_A_DAY = 40        # a normal month has about 20 requests
ADDRESS = re.compile(r"[a-z0-9._%+'-]{1,64}@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,24}", re.I)
_confirmed: dict = {}         # mailbox -> when we tried, in this process only (a restart starts at zero)
_confirm_lock = threading.Lock()


def _random_letters(text: str) -> bool:
    """One word of 10 or more letters whose capitals start in the middle three times or more
    (GgLgonpKAgzDkyNZB), the way the form's robots fill it in. The address beside it is often a stranger's."""
    return bool(re.fullmatch(r"[A-Za-z]{10,}", text)) and len(re.findall(r"[a-z][A-Z]", text)) >= 3


def _filled_in_by_robot(*answers: str) -> bool:
    """Two or more of brand, category and competitors are random letters. One alone can be a real name."""
    return sum(map(_random_letters, answers)) >= 2


def _in_background(work, *args) -> None:
    """After the lead mail is out: the visitor never waits for this and never sees it fail."""
    threading.Thread(target=work, args=args).start()


def _mailbox(address: str) -> str:
    """kari+a@x.com, k.ari@x.com and Kari@x.com can all be one person's mailbox: count them as one."""
    name, _, domain = address.lower().rpartition("@")
    return name.split("+")[0].replace(".", "") + "@" + domain


def build_confirmation(to: str) -> MIMEText:
    msg = MIMEText(CONFIRMATION_TEXT, "plain")
    msg["From"] = formataddr(("Redaccel", _mail_config()["sender"]))
    msg["To"] = to
    msg["Subject"] = CONFIRMATION_SUBJECT
    msg["Auto-Submitted"] = "auto-replied"  # an out-of-office must not answer it
    return msg


def send_confirmation(to: str) -> str:
    """Send it, or say why not. The outcome goes to the log beside AUDIT_SUBMISSION, where the mini reads both."""
    now, key = time.time(), _mailbox(to)
    with _confirm_lock:
        for old in [a for a, t in _confirmed.items() if now - t > CONFIRM_AGAIN_S]:
            del _confirmed[old]
        if not ADDRESS.fullmatch(to):
            outcome = "not sent: address not readable"
        elif key in _confirmed:
            outcome = "not sent: had one within a day"
        elif sum(now - t < 3600 for t in _confirmed.values()) >= CONFIRM_MAX_AN_HOUR:
            outcome = "not sent: too many this hour"
        elif len(_confirmed) >= CONFIRM_MAX_A_DAY:
            outcome = "not sent: too many today"
        else:
            _confirmed[key], outcome = now, ""  # a try counts, sent or not: a server can take the mail and then hang up
    if not outcome:
        try:
            cfg = _mail_config()
            _deliver(build_confirmation(to), cfg["sender"], to, cfg)
            outcome = "sent"
        except Exception as e:
            outcome = "failed: " + type(e).__name__
    print("AUDIT_CONFIRMATION " + json.dumps({"email": to[:300], "outcome": outcome}), flush=True)
    return outcome


def send_email(reply_to_email: str, subject: str, email_body: str):
    """Send email using SMTP."""
    try:
        cfg = _mail_config()
        smtp_username = cfg["username"]
        smtp_password = cfg["password"]
        sender_email = cfg["sender"]
        recipient_email = RECIPIENT_EMAIL

        # Hostinger requires authentication
        if not smtp_username or not smtp_password:
            error_msg = "Email credentials not configured. Please set MAIL_USERNAME and MAIL_PASSWORD as environment variables (in .env file for local, or in Render dashboard for production)."
            print(f"Error: {error_msg}")
            return False, error_msg

        msg = build_message(reply_to_email, subject, email_body)

        _deliver(msg, sender_email, recipient_email, cfg)
        return True, None
        
    except Exception as e:
        error_msg = str(e)
        print(f"Error sending email: {error_msg}")
        return False, error_msg

def _fetch_calendly_details(event_uri: Optional[str], invitee_uri: Optional[str]):
    """
    Best-effort enrichment of meeting details (start/end time, etc.) from Calendly's API.
    Requires CALENDLY_API_TOKEN to be set in the environment.
    """
    token = os.getenv("CALENDLY_API_TOKEN", "").strip()
    if not token:
        return None

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    details = {
        "event_uri": event_uri,
        "invitee_uri": invitee_uri,
    }

    try:
        if invitee_uri:
            inv = requests.get(invitee_uri, headers=headers, timeout=12)
            inv.raise_for_status()
            invitee_resource = inv.json().get("resource", {})
            details["invitee_name"] = invitee_resource.get("name")
            details["invitee_email"] = invitee_resource.get("email")
            details["scheduled_event"] = invitee_resource.get("scheduled_event") or invitee_resource.get("event")
            # If Calendly has custom Q&A configured, it may show up here:
            details["questions_and_answers"] = invitee_resource.get("questions_and_answers")

            # Prefer the scheduled_event URI from the invitee response if present.
            if not event_uri and details.get("scheduled_event"):
                event_uri = details["scheduled_event"]
                details["event_uri"] = event_uri

        if event_uri:
            ev = requests.get(event_uri, headers=headers, timeout=12)
            ev.raise_for_status()
            event_resource = ev.json().get("resource", {})
            details["event_name"] = event_resource.get("name")
            details["start_time"] = event_resource.get("start_time")
            details["end_time"] = event_resource.get("end_time")
            details["status"] = event_resource.get("status")
            details["location"] = event_resource.get("location")

        return details
    except Exception as e:
        print(f"Calendly enrichment failed: {e}")
        return details


@app.route('/api/contact', methods=['POST'])
def contact():
    """Handle contact form submission."""
    try:
        data = request.json
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        company = data.get('company', '').strip()
        message = data.get('message', '').strip()
        
        if not name or not email or not message:
            return jsonify({'success': False, 'error': 'Name, email, and message are required'}), 400
        
        # Validate email format
        if '@' not in email or '.' not in email.split('@')[1]:
            return jsonify({'success': False, 'error': 'Please enter a valid email address'}), 400
        
        subject = f'New Contact Form Submission from {name}'
        email_body = f"""New contact form submission from Redaccel website:

Name: {name}
Email: {email}
Company: {company if company else 'Not provided'}

Message:
{message}

---
This email was sent from the Redaccel contact form.
"""

        # Send email
        success, error = send_email(email, subject, email_body)
        
        if success:
            return jsonify({'success': True, 'message': 'Your inquiry has been sent to contact@redaccel.com. We\'ll get back to you soon!'})
        else:
            # Provide helpful error message
            error_message = 'Failed to send message. '
            if 'authentication' in error.lower() or 'login' in error.lower():
                error_message += 'Email server authentication failed. Please check your email configuration.'
            elif 'connection' in error.lower() or 'refused' in error.lower():
                error_message += 'Could not connect to email server. Please check your internet connection.'
            else:
                error_message += 'Please try again later or contact us directly at contact@redaccel.com'
            
            return jsonify({'success': False, 'error': error_message}), 500
        
    except Exception as e:
        print(f"Error in contact endpoint: {str(e)}")
        return jsonify({'success': False, 'error': 'An unexpected error occurred. Please try again later.'}), 500


@app.route('/api/booking', methods=['POST'])
def booking():
    """
    Called from the Calendly embed after an invitee schedules a meeting.
    We email contact@redaccel.com with the lead intake + meeting details.
    """
    try:
        data = request.json or {}
        lead = data.get("lead") or {}
        calendly = data.get("calendly") or {}

        name = str(lead.get("name", "")).strip()
        email = str(lead.get("email", "")).strip()
        business = str(lead.get("business", "")).strip()
        goals = str(lead.get("goals", "")).strip()
        found_us = str(lead.get("found_us", "")).strip()
        page_url = str(data.get("page_url", "")).strip()

        event_uri = str(calendly.get("event_uri", "") or "").strip() or None
        invitee_uri = str(calendly.get("invitee_uri", "") or "").strip() or None

        if not name or not email or not business or not goals or not found_us:
            return jsonify({"success": False, "error": "Missing required lead fields"}), 400

        if '@' not in email or '.' not in email.split('@')[1]:
            return jsonify({"success": False, "error": "Please enter a valid email address"}), 400

        calendly_details = _fetch_calendly_details(event_uri=event_uri, invitee_uri=invitee_uri)

        subject = f"New meeting booking: {name} ({found_us})"

        lines = [
            "New meeting booking (via Redaccel website)",
            "",
            f"Name: {name}",
            f"Email: {email}",
            f"Business: {business}",
            f"Package / goals: {goals if goals else 'Not provided'}",
            f"How they found us: {found_us}",
        ]

        if page_url:
            lines.append(f"Page URL: {page_url}")

        lines += ["", "Calendly booking:"]

        if calendly_details and calendly_details.get("start_time"):
            lines.append(f"Start time: {calendly_details.get('start_time')}")
        if calendly_details and calendly_details.get("end_time"):
            lines.append(f"End time: {calendly_details.get('end_time')}")
        if calendly_details and calendly_details.get("event_name"):
            lines.append(f"Event name: {calendly_details.get('event_name')}")

        if event_uri:
            lines.append(f"Event URI: {event_uri}")
        if invitee_uri:
            lines.append(f"Invitee URI: {invitee_uri}")

        if calendly_details and calendly_details.get("questions_and_answers"):
            lines += ["", "Calendly questions & answers:"]
            for qa in calendly_details.get("questions_and_answers") or []:
                q = (qa.get("question") or "").strip()
                a = (qa.get("answer") or "").strip()
                if q or a:
                    lines.append(f"- {q}: {a}")

        if calendly_details is None:
            lines += [
                "",
                "Note: CALENDLY_API_TOKEN is not set, so meeting time may not be included above.",
                "You will still receive the booking in Calendly + your connected calendar as usual."
            ]

        email_body = "\n".join(lines) + "\n"

        success, error = send_email(email, subject, email_body)
        if success:
            return jsonify({"success": True})
        return jsonify({"success": False, "error": error or "Failed to send email"}), 500

    except Exception as e:
        print(f"Error in booking endpoint: {str(e)}")
        return jsonify({"success": False, "error": "An unexpected error occurred. Please try again later."}), 500

if __name__ == '__main__':
    import sys
    import atexit
    
    # Auto-start in background if requested
    if '--background' in sys.argv or '--bg' in sys.argv:
        import subprocess
        import os
        script_path = os.path.abspath(__file__)
        subprocess.Popen([sys.executable, script_path], 
                        stdout=open('redaccel_server.log', 'a'),
                        stderr=subprocess.STDOUT,
                        start_new_session=True)
        print("✅ Server starting in background...")
        print("📍 Access at: http://localhost:5002")
        print("📝 Logs: tail -f redaccel_server.log")
        sys.exit(0)
    
    local_ip = get_local_ip()
    print("\n" + "="*60)
    print("🚀 Redaccel Marketing Website - Server Starting")
    print("="*60)
    print("\n📍 Server running at:")
    print(f"   Local:  http://localhost:5002")
    print(f"   Network: http://{local_ip}:5002")
    print("\n📝 Open either URL in your browser to view the site")
    print("\n⚠️  Press Ctrl+C to stop the server\n")
    print("="*60 + "\n")
    
    # Register cleanup function
    def cleanup():
        print("\n🛑 Server shutting down...")
    
    atexit.register(cleanup)
    
    # Use PORT from environment (for Render) or default to 5002
    port = int(os.getenv('PORT', 5002))
    # Disable debug mode in production (Render sets FLASK_ENV or similar)
    debug_mode = os.getenv('FLASK_ENV') == 'development' or os.getenv('DEBUG') == 'True'
    
    app.run(debug=debug_mode, host='0.0.0.0', port=port, use_reloader=False)
