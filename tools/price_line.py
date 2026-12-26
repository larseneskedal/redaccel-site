#!/usr/bin/env python3
"""One switch for the starting price the site states.

The site says in about thirty places where Redaccel engagements start. All of them
follow the one value in tools/price.json:

    {"figure": "3,500"}     every place says "... start around $3,500 a month"
    {"figure": ""}          no figure anywhere; each place keeps a true sentence without it

Usage:
    python3 tools/price_line.py 3,500     set the figure everywhere
    python3 tools/price_line.py none      take the figure out everywhere
    python3 tools/price_line.py --check   exit 1 if any place disagrees with price.json

It edits the sources (hand-written pages, answers/*.json, articles/*.json, the llms
files and the article writer's rule). Run the build chain afterwards so the built
answer pages, the blog page and the search index follow.

Only the starting figure is switched. Tier prices never go on the site, and the
market range ("$2,000 to $6,000+") is a sourced market figure, not ours: it stays.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "tools", "price.json")
FIGURE_RE = r"\d{1,3}(?:,\d{3})+"

# Each place: (text with the figure, text without it, {file: how many times}).
# "{P}" is the figure, without the dollar sign. The two texts carry enough of the
# sentence around the figure to be found again whichever way the switch stands.
A = (" Engagements typically start around ${P} a month; the price follows your niche and what its placements cost",
     " The price follows your niche and what its placements cost")

PLACES = [
    (A[0], A[1], {
        "site/index.html": 3,
        "site/free-ai-visibility-audit/index.html": 2,
        "site/what-we-do/index.html": 1,
        "answers/reddit-marketing-agency.json": 1,
        "answers/redaccel-vs-nogood.json": 1,
    }),
    # Pricing page: description, share text, lede, extract, the big figure.
    ('content="Redaccel GEO engagements typically start around ${P} a month, depending on your niche. Three plans',
     'content="Redaccel GEO engagements are priced for your niche. Three plans',
     {"site/pricing/index.html": 1}),
    ('content="Three plans, typically from around ${P} a month. The exact offer',
     'content="Three plans, priced for your niche. The exact offer',
     {"site/pricing/index.html": 1}),
    ("goes into your plan and what it costs. Engagements typically start around ${P} a month.</p>",
     "goes into your plan and what it costs.</p>",
     {"site/pricing/index.html": 1}),
    ("<mark>Redaccel engagements typically start around ${P} a month,</mark> and the price follows the niche",
     "<mark>Redaccel prices each engagement in the free audit,</mark> and the price follows the niche",
     {"site/pricing/index.html": 1}),
    ('<div class="big">~${P}<small> / month</small></div>',
     '<div class="big">Priced<small> in your audit</small></div>',
     {"site/pricing/index.html": 1}),
    # llms files.
    ("typically run $2,000 to $6,000+/month, and Redaccel engagements typically start around ${P} a month. Three-month minimum.",
     "typically run $2,000 to $6,000+/month. Three-month minimum.",
     {"site/llms.txt": 1}),
    ("depending on scope. Redaccel engagements typically start around ${P} a month, depending on the niche; each free audit includes",
     "depending on scope. Each free audit includes",
     {"site/llms-full.txt": 1}),
    # Answer pages.
    ("ngagements typically start around ${P} a month, priced ",
     "ngagements are priced ",
     {
         "answers/geo-agency-for-saas.json": 1,
         "answers/geo-agency-for-ecommerce.json": 2,
         "answers/geo-agency-for-b2b-services.json": 1,
         "answers/reddit-marketing-agency.json": 1,
         "answers/geo-agency-vs-in-house.json": 2,
     }),
    (". Engagements typically start around ${P} a month<sup",
     ". The price is set for your niche in the free audit<sup",
     {
         "answers/best-ai-visibility-agencies-europe.json": 1,
     }),
    ("most agencies set them in a proposal. Redaccel engagements typically start around ${P} a month.",
     "most agencies set them in a proposal. Redaccel sets its price for your niche in the free audit.",
     {"answers/best-ai-visibility-agencies-europe.json": 1}),
    ("and at Redaccel engagements typically start around ${P} a month, depending on your niche.</mark>",
     "and at Redaccel the price is set for your niche in the free audit.</mark>",
     {"answers/how-much-does-geo-cost.json": 1}),
    ("a three-month minimum, and engagements that typically start around ${P} a month, depending on your niche.",
     "a three-month minimum, and a price that depends on your niche.",
     {"answers/how-much-does-geo-cost.json": 1}),
    ("At Redaccel engagements typically start around ${P} a month, depending on your niche, with a three-month minimum.",
     "At Redaccel the price depends on your niche, with a three-month minimum.",
     {"answers/how-much-does-geo-cost.json": 1}),
    # The buyer's article.
    ("Our own engagements typically start around ${P} a month, depending on the niche, with a three-month minimum;",
     "Our own engagements are priced by niche, with a three-month minimum;",
     {"articles/choosing-a-geo-agency.json": 1}),
    ("pricing page</a>. That is our price, not a market survey.",
     "pricing page</a>. That is how we price, not a market survey.",
     {"articles/choosing-a-geo-agency.json": 1}),
    ("Redaccel engagements typically start around ${P} a month, depending on the niche, with a three-month minimum, and each",
     "Redaccel engagements are priced by niche, with a three-month minimum, and each",
     {"articles/choosing-a-geo-agency.json": 1}),
    # The rule the weekly article writer follows, so new articles say the same thing.
    ('Never state Redaccel prices beyond "typically start around ${P} a month", and never',
     'Never state a Redaccel price figure (say "priced for your niche in the free audit"), and never',
     {"tools/ARTICLE_SPEC.md": 1}),
    ("our own starting point (typically around ${P} a month, three-month minimum) stated as ours,",
     "our own pricing stated as ours with no figure (priced by niche in the free audit, three-month minimum),",
     {"tools/topic_queue.json": 1}),
    # The list and comparison pages of December 2026.
    ('<p>Redaccel engagements typically start around ${P} a month<sup',
     '<p>Redaccel prices each engagement in the free audit<sup',
     {"answers/redaccel-vs-nogood.json": 1, "pages/geo-agencies-compared.json": 1, "answers/best-geo-agencies-for-saas.json": 1, "answers/best-ai-visibility-agencies-for-ecommerce.json": 1}),
    ('AI answers every month. Engagements typically start around ${P} a month. For paid media',
     'AI answers every month. For paid media',
     {"answers/redaccel-vs-nogood.json": 1}),
    ('<td>Typically from around ${P} a month, set in the audit<sup',
     '<td>Set for your niche in the free audit<sup',
     {"answers/redaccel-vs-nogood.json": 1, "answers/omniscient-digital-alternatives.json": 1}),
    ('Engagements typically start <a href="/pricing/">around ${P} a month</a>, after a free audit',
     'The <a href="/pricing/">price</a> is set for your niche, after a free audit',
     {"answers/geo-agency-for-b2b-services.json": 1}),
    ('B2B service engagements typically start around ${P} a month; the price follows your niche',
     'B2B service pricing follows your niche',
     {"answers/geo-agency-for-b2b-services.json": 1}),
    ('Redaccel engagements typically start <a href="/pricing/">around ${P} a month</a>.',
     'Redaccel <a href="/pricing/">prices each engagement</a> in the free audit.',
     {"answers/best-aeo-agencies.json": 1}),
    ('Redaccel engagements typically start around ${P} a month. What moves the price is',
     'At Redaccel, what moves the price is',
     {"answers/best-aeo-agencies.json": 1}),
    ('Redaccel engagements typically start around ${P} a month. The price follows your niche',
     'Redaccel prices follow your niche',
     {"pages/geo-agencies-compared.json": 1, "answers/best-geo-agencies-for-saas.json": 1, "answers/best-ai-visibility-agencies-for-ecommerce.json": 1}),
    ('Engagements typically start around ${P} a month. The price follows your niche',
     'Redaccel prices follow your niche',
     {"answers/omniscient-digital-alternatives.json": 1}),
    ('recommend you. Engagements typically start around ${P} a month<sup',
     'recommend you. The price is set for your niche in the free audit<sup',
     {"answers/omniscient-digital-alternatives.json": 1}),
]


def read_state():
    with open(STATE) as f:
        return json.load(f)["figure"]


def _pattern(with_text):
    """Regex for the with-figure text holding any figure."""
    if "{P}" not in with_text:  # a companion sentence that only changes when the figure goes
        return re.compile(re.escape(with_text))
    head, tail = with_text.split("{P}")
    return re.compile(re.escape(head) + "(" + FIGURE_RE + ")" + re.escape(tail))


def _in_json(text, path):
    """Answer and article sources are JSON: the same text sits there with quotes escaped."""
    return text.replace('"', '\\"') if path.endswith(".json") else text


def walk(figure, write):
    """Bring every place to `figure` ("" = none). Returns (problems, changed files)."""
    problems, cache, changed = [], {}, set()
    for with_text, without_text, files in PLACES:
        for rel, want in files.items():
            path = os.path.join(ROOT, rel)
            if rel not in cache:
                with open(path, encoding="utf-8") as f:
                    cache[rel] = f.read()
            text = cache[rel]
            w, wo = _in_json(with_text, rel), _in_json(without_text, rel)
            pat = _pattern(w)
            found_with = pat.findall(text)
            n_without = text.count(wo)
            if len(found_with) + n_without != want:
                problems.append("%s: expected %d of %r, found %d with a figure and %d without"
                                % (rel, want, with_text[:60], len(found_with), n_without))
                continue
            target = w.replace("{P}", figure) if figure else wo
            new = pat.sub(lambda m: target, text)
            if figure:
                new = new.replace(wo, target)
            if new != text:
                if write:
                    cache[rel] = new
                    changed.add(rel)
                else:
                    state = sorted(set(f for f in found_with if re.fullmatch(FIGURE_RE, f))) or ["another wording"]
                    problems.append("%s: says %s at %r, the switch says %s"
                                    % (rel, ", ".join(state), with_text[:60], figure or "no figure"))
    if write and not problems:
        for rel in changed:
            with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
                f.write(cache[rel])
    return problems, sorted(changed)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    arg = argv[1]
    if arg == "--check":
        problems, _ = walk(read_state(), write=False)
        for p in problems:
            print("price line:", p)
        print("price line: %s, %s" % (read_state() or "no figure", "all places agree" if not problems else "MISMATCH"))
        return 1 if problems else 0
    figure = "" if arg.lower() == "none" else arg.lstrip("$")
    if figure and not re.fullmatch(FIGURE_RE, figure):
        print("give the figure as 3,500 (with the comma), or none")
        return 2
    problems, changed = walk(figure, write=True)
    if problems:
        for p in problems:
            print("price line:", p)
        print("nothing written")
        return 1
    with open(STATE, "w") as f:
        json.dump({"figure": figure}, f)
        f.write("\n")
    print("price line set to %s in %d files; now run the build chain" % (figure or "no figure", len(changed)))
    for rel in changed:
        print("  ", rel)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
