"""
The starting price the site states follows one switch, tools/price.json.

Written 2026-11-30: Google's AI answers were quoting an old "around $2,000 a month" from
one of our pages after the price had changed. A figure in one place and another figure
(or none) in the next is what these tests refuse. Change the price with
tools/price_line.py, never by hand.
"""
import glob
import importlib.util
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")

_spec = importlib.util.spec_from_file_location("price_line", os.path.join(ROOT, "tools", "price_line.py"))
price_line = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(price_line)

FIGURE = r"(\d{1,3}(?:,\d{3})+)"
# Every way the site words our own starting price. The market range is worded
# "typically run $2,000 to $6,000" and is not ours, so it does not match.
OWN_PRICE = re.compile(r"(?:start|starts|starting|from|typically) around \$" + FIGURE + r"|~\$" + FIGURE)


def _site_texts():
    files = glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)
    files += [os.path.join(SITE, n) for n in ("llms.txt", "llms-full.txt", "search-index.json")]
    for f in sorted(files):
        with open(f, encoding="utf-8") as fh:
            yield os.path.relpath(f, ROOT), fh.read()


def test_every_price_place_follows_the_switch():
    problems, _ = price_line.walk(price_line.read_state(), write=False)
    assert not problems, "\n".join(problems)


def test_built_site_states_no_other_starting_price():
    figure = price_line.read_state()
    wrong = []
    for rel, text in _site_texts():
        for m in OWN_PRICE.finditer(text):
            found = m.group(1) or m.group(2)
            if found != figure:
                wrong.append("%s says $%s, the switch says %s (rebuild after tools/price_line.py?)"
                             % (rel, found, figure or "no figure"))
    assert not wrong, "\n".join(wrong)


def test_built_pages_carry_the_figure_when_there_is_one():
    figure = price_line.read_state()
    if not figure:
        return
    for rel in ("site/pricing/index.html", "site/how-much-does-geo-cost/index.html",
                "site/redaccel-vs-nogood/index.html", "site/blog/choosing-a-geo-agency/index.html",
                "site/llms.txt"):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            assert "$" + figure in fh.read(), rel + " does not state $" + figure


def test_no_tier_prices_on_the_site():
    # The three package prices are for the audit and the offer, never the site.
    # "$12,000+" is the sourced SEO market range on /geo-vs-seo/, so only the bare figure counts.
    for rel, text in _site_texts():
        assert "$6,500" not in text, rel
        assert not re.search(r"\$12,000(?!\+)", text), rel


def test_site_says_three_plans_not_two_options():
    # Since 29 Nov 2026 there are three plans and the audit shows which fits. The old
    # "two tailored options, a focused one and a full one" must not come back. The
    # Black Week page is a dated offer that closed on 30 Nov and is left as it was.
    old = re.compile(r"two (?:tailored )?options|both options|focused option|a full one|option (?:one|two)\b", re.I)
    for rel, text in _site_texts():
        if "black-week" in rel:
            continue
        m = old.search(text)
        assert not m, "%s still says %r" % (rel, m.group(0))
