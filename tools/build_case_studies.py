#!/usr/bin/env python3
"""Build the case-study pages and patch the client-name passages, 2026-09-24.

Johan's decision (2026-09-24): describe one client anonymously as a content creator software
company, add Peptide Bureau, and drop Kalshi and Roobet from the site. 2026-10-25: one former
client asked to be removed; it is gone from the site and must never be added back.
Run from the repo root: python3 tools/build_case_studies.py
Idempotent: re-running rewrites the same files. Redesign 2026-10: pages now use the shared
head, header, footer and CTA from tools/_parts.py. The one-off 2026-09-24 patches to about,
home, the Reddit page, llms files, sitemap and redaccel_app.py were applied then and are in
git history; they are no longer re-run, so this script only writes the case-study pages and the hub.
2026-12-03 (Johan): three more anonymous cases (an online course business, a restaurant in Europe,
a shipping service business) and the revenue figure on the content creator software case. A client
that has not agreed to be named is never recognisable here: no name, place, product, subreddit,
thread, keyword or quote. The source of every number is in the Businesses repo,
redaccel/topics/redaccel-site/case-study-sources-2026-12-03.md, not in this repo.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _parts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
TODAY = "2026-09-24"


def read(p):
    with open(os.path.join(ROOT, p)) as f:
        return f.read()


def write(p, s):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write(s)


HEADER = "<body>\n" + _parts.header("/case-studies/") + "\n\n"
def footer(updated="September 2026"):
    return "\n" + _parts.FOOTER.format(updated=updated) + "\n</body>\n</html>\n"


DEC = {"published": "2026-12-03", "modified": "2026-12-03", "updated": "December 2026"}
FINE_OLD = ("Numbers are the client's own campaign report figures at the end of the period stated. Reddit views are "
            "the totals shown on the posts. Google positions were checked from a logged-out US browser at the time.")

CASES = [
    {
        "slug": "content-creator-software",
        "name": "Content creator software company",
        "short": "Content creator software",
        "category": "High-ticket software for content creator businesses (client name withheld at their request)",
        "period": "Summer 2025, first 30 days, then extended and doubled",
        "kicker": "Creator software &middot; summer 2025",
        "blurb": "Posts, comments and inbound DM handling for a high-ticket software company. The client doubled the programme for month two.",
        "flag": "Campaign",
        "deliverables": "6 posts, about 100 comments, inbound DM handling and reputation monitoring in month one",
        "title": "Case study: a content creator software company, $300K+ in new annual recurring revenue after a $13K campaign",
        "meta": "How a $13K campaign by Redaccel brought a content creator software company at least $300K in new annual recurring revenue, 300,000 views in 30 days and the number 1 Google result for its brand name. Client name withheld.",
        "stats": [("$300K+", "new annual recurring revenue measured after a $13K campaign"), ("300K+", "views in 30 days"), ("#1", "Google result for the brand name, above the company's own site")],
        "objective": "Establish a fast-growing, high-ticket software company as a trusted, community-endorsed option for people starting a content creator business, drive long-term Google and AI visibility for the brand name, and turn the inbound questions into customers.",
        "strategy": [
            "Experience-based posts in the communities where the buyers already are: the side project, online income and entrepreneur communities.",
            "Natural comments from aged accounts to set the tone early and keep the threads honest and useful.",
            "Threads built around the brand name and the questions a buyer asks before a five-figure decision.",
            "Sentiment monitoring: hostile or misleading claims answered with facts, accurate narratives reinforced.",
            "Inbound DMs answered directly, with product questions and use cases explained, and interested people guided to the company.",
        ],
        "results": [
            "At least $300,000 in new annual recurring revenue was measured after the campaign, against a campaign cost of $13,000.",
            "More than 300,000 views across posts and comments in the first 30 days; over 100,000 on our own posts alone.",
            "The number 1 Google result for the brand name, ranking above the company's own website, created by the campaign.",
            "Around 40 leads who reached out by DM in the first month, and new DMs still arriving daily after posting stopped.",
            "Confirmed purchases attributed to those DM conversations.",
            "The client doubled the programme for month two: 12 posts and 200 comments.",
        ],
        "impact": "The threads act as permanent, Google-ranked social proof that shapes the first impression of anyone researching the brand, and the DM channel turned research into revenue. It is an acquisition channel that compounds over time and delivers what paid ads cannot: real conversations with people who are already convinced by other people.",
        "fineprint": "Views, leads and Google positions are the campaign report figures at the end of the period stated. Views are the totals shown on the posts. Google positions were checked from a logged-out US browser at the time. The revenue figure is the minimum measured after the campaign, in US dollars. The client is not named, at their request.",
        "modified": "2026-12-03",
        "updated": "December 2026",
    },
    {
        "slug": "online-course-business",
        "name": "Online course business",
        "short": "Online course business",
        "category": "An online course business (client not named)",
        "period": "October to November 2026, month one",
        "kicker": "Online courses &middot; month one",
        "blurb": "Reddit posts and comments, videos and articles on the pages the AI engines already cite, tracked daily against a fixed set of buyer questions.",
        "flag": "AI visibility campaign",
        "deliverables": "5 Reddit posts and 29 comments live when the month was read, 3 YouTube videos, 6 answers and responses on open platforms, and articles on sites the engines already cite",
        "title": "Case study: an online course business, 3x share of voice in AI answers in the first month",
        "meta": "How Redaccel took an online course business from 1.6 percent to 5.2 percent share of voice in AI answers in its first campaign month, with 25 of 40 answers naming it citing a page we placed. Client not named.",
        "stats": [("3x", "share of voice in AI answers in the first month, from 1.6% to 5.2%"), ("62%", "of AI answers naming the business cite a page we placed, up from 9%: 1 of 11, then 25 of 40"), ("402", "AI answers cited a page we placed or worked on")],
        "h_objective": "The situation",
        "objective": "An online course business in a crowded category, where buyers ask AI which course to pick before they pay. On the first day of daily tracking its share of voice in those answers was 1.6 percent, and the few answers that named it leaned on course marketplaces, review sites and its own site.",
        "strategy": [
            "The audit came first: the buyers' questions were run across the AI engines and every page each answer cited was recorded. That list became the target list.",
            "Reddit posts with the business as the subject, and comments in the threads the engines already cite for those questions.",
            "YouTube videos about the business, because the engines cite video for this kind of question.",
            "Articles on sites the engines already read in the category, and answers on Quora and Medium.",
            "The same questions tracked every day, so every change could be read against the starting point.",
        ],
        "h_results": "The numbers",
        "results": [
            "Share of voice in AI answers went from 1.6 percent on the first day of daily tracking, 12 October 2026, to an average of 5.2 percent over the seven days to 18 November. That is a little over three times the starting point.",
            "In the week of 20 October, 1 of the 11 AI answers that named the business cited a page we had placed (9 percent). In the week to 16 November it was 25 of 40 (62 percent).",
            "402 AI answers cited a page we had placed or worked on: a post, a comment thread, a video or an article. Each page is counted from its first day live to 16 November.",
            "In the week of 20 October Gemini did not name the business in any of its 98 answers. In the week to 16 November it named it in 6 of 189.",
            "In that last week YouTube and Reddit were the two sources cited most in the answers naming the business, and the pages behind them were ours.",
        ],
        "h_impact": "How long it took",
        "impact": "One campaign month, 16 October to 15 November 2026. The first answer citing one of our pages came in the week of 20 October, inside the first two weeks, and the share of voice average above is from the week the month closed.",
        "fineprint": "Share of voice is the business's share of all brand mentions in the AI answers to a fixed set of buyer questions, read every day. Single days swing, so the end figure is a seven-day average and the starting figure is the first tracked day. Figures are from the month one campaign report. The client is not named.",
        **DEC,
    },
    {
        "slug": "restaurant-in-europe",
        "name": "Restaurant in Europe",
        "short": "Restaurant in Europe",
        "category": "A restaurant in Europe (client not named)",
        "period": "October to November 2026, month one",
        "kicker": "Restaurant &middot; month one",
        "blurb": "First place on the guide pages the AI engines read for guest questions, plus Reddit and video, measured against the audit.",
        "flag": "AI visibility campaign",
        "deliverables": "first place on a top restaurants page and first in four more guide lists, Reddit comments and posts in the threads the engines cite, two YouTube videos and a brief for the restaurant's own website",
        "title": "Case study: a restaurant in Europe, from 13 percent to 58 percent of AI answers on a first-time visitor's dinner question in one month",
        "meta": "How Redaccel took a restaurant in Europe from 13 percent to 58 percent of AI answers naming it when a first-time visitor asks where to have dinner, in one month, and from 45.6 percent to 57.6 percent across all guest questions. ChatGPT names it in 82 percent of its answers. Client not named.",
        "card_metric": ("13% &rarr; 58%", "of AI answers name the restaurant when a first-time visitor asks where to have dinner, after one month"),
        "stats": [("58%", "of AI answers name the restaurant when a first-time visitor asks where to have dinner, up from 13% at the audit: 1 of 8 answers, then 39 of 67"), ("82%", "of ChatGPT answers name it (402 of 487), more than any other restaurant we track"), ("57.6%", "of answers across all guest questions name it, up from 45.6% at the audit")],
        "h_objective": "The situation",
        "objective": "A restaurant whose guests ask AI where to eat before they book. At the audit the engines named it in 45.6 percent of the answers to those questions, and in 1 of 8 answers when a first-time visitor asked where to have dinner.",
        "strategy": [
            "The audit recorded which pages the engines cite when guests ask where to eat. Those pages became the target list.",
            "Placements on the guide pages the engines already read: first place on a top restaurants page, and first in four more guide lists.",
            "Reddit comments and posts in the threads the engines cite for the same questions.",
            "Two YouTube videos, and a brief for the restaurant's own website.",
            "The same questions tracked every day, so the month could be read against the audit.",
        ],
        "h_results": "The numbers",
        "results": [
            "When a first-time visitor asks AI where to have dinner to try the local cuisine, the restaurant was named in 1 of 8 answers at the audit (13 percent) and in 39 of 67 answers over the month (58 percent).",
            "Across all the guest questions, on the same engines, it was named in 57.6 percent of answers over the month (846 of 1,469), against 45.6 percent at the audit (93 of 204).",
            "ChatGPT named it in 82 percent of its answers (402 of 487), up from 70 percent at the audit, and gave it a larger share of mentions than any other restaurant we track.",
            "Google's AI Overviews went from 39 percent to 56.8 percent, and Gemini from 23 percent to 33 percent.",
            "On questions asked in English, the ones visitors ask, it went from 45.3 percent to 63.8 percent.",
            "Its share of all restaurant mentions in those answers rose from 13.5 percent to 16.4 percent.",
            "The top restaurants page where we placed it first was cited in 203 AI answers in its first 17 days, and 171 of those answers named the restaurant.",
        ],
        "h_impact": "How long it took",
        "impact": "One campaign month. The audit read was taken on 30 September and 1 October 2026, and the month one figures are daily reads from 27 October to 18 November. The first guide placement went live on 2 November and the engines were citing it within the same month.",
        "fineprint": "An answer counts as naming the restaurant only when its name is in the text of the answer. The audit was a single read over two days with a different tracking tool, and the month one figure is the total of daily reads on the same questions and engines, so read the direction more than the last decimal. Figures are from the month one campaign report. The client is not named.",
        **DEC,
    },
    {
        "slug": "shipping-service-business",
        "name": "Shipping service business",
        "short": "Shipping service business",
        "category": "A shipping service business (client not named)",
        "period": "Three months to the top spot, held for more than a year",
        "kicker": "Shipping services &middot; 3 months",
        "blurb": "A Reddit campaign for a shipping service business, aimed at the search term worth the most in its niche. The ranking held for more than a year.",
        "deliverables": "",
        "title": "Case study: a shipping service business, number 1 on Google for the highest value keyword in its niche",
        "meta": "Redaccel took a shipping service business to the number 1 Google ranking for the highest value keyword in its niche in 3 months, and the ranking held for more than a year. Client not named.",
        "stats": [("#1", "Google ranking for the highest value keyword in its niche"), ("3 months", "from the start of the work to the top spot"), ("1 year+", "the ranking held")],
        "h_objective": "The situation",
        "objective": "A shipping service business in a niche where one search term is worth more than all the others. The goal was the top spot on Google for that search.",
        "strategy": [
            "A Reddit campaign: threads and comments written around the highest value search in its niche.",
            "Google ranks Reddit threads high for buyer searches, so Reddit work shows up in the search results as well as on Reddit.",
        ],
        "h_results": "The numbers",
        "results": [
            "The number 1 Google ranking for the highest value keyword in the niche, reached 3 months after the work started.",
            "The ranking held for more than a year.",
        ],
        "h_impact": "How long it took",
        "impact": "Three months to reach the top spot, and more than a year at the top after that.",
        "fineprint": "This campaign ran before our current tracking, so this page states the one result and no traffic or lead figures. The keyword is not published because it would name the client.",
        "more": '<a href="/geo-agency-for-b2b-services/">GEO agency for B2B service businesses</a>',
        **DEC,
    },
    {
        "slug": "peptide-bureau",
        "name": "Peptide Bureau",
        "short": "Peptide Bureau",
        "category": "A peptide education site with an affiliate model",
        "period": "August to September 2026, ongoing",
        "kicker": "Peptide education &middot; ongoing",
        "blurb": "Built from zero with Reddit as the lead channel and no money spent. ChatGPT is now the biggest known source of buyers, and AI visibility is up more than 300 percent.",
        "deliverables": "More than 100 Reddit comment placements across 60 subreddits, each logged and survival-checked",
        "title": "Case study: Peptide Bureau, funnel value from $0 to $200K+ a year in 5 months, with $0 spent",
        "meta": "Peptide Bureau is a peptide education site with an affiliate model, built from nothing with Reddit as the lead channel. Funnel value went from $0 to $200K+ a year in the first 5 months with $0 spent, ChatGPT is the biggest known source of buyers, and AI visibility is up more than 300 percent.",
        "stats": [("$200K+", "funnel value a year, from $0 in the first 5 months, with $0 spent"), ("ChatGPT", "is the biggest known source of buyers"), ("300%+", "rise in AI visibility since the campaign began")],
        "objective": "Build a brand-new site into one the AI engines name when buyers ask about peptides. Peptide Bureau started with no audience, no links and no search presence. The work was Reddit: useful, disclosed comments in the threads where people compare peptide vendors and protocols, and where the AI engines go to build their answers.",
        "strategy": [
            "A fixed set of buyer questions measured across the AI engines on day zero, so the change could be attributed rather than assumed.",
            "Comment placements in the threads the engines already cite: more than 100 placements across 60 subreddits, each logged with its permalink and checked weekly for survival.",
            "Every placement written for the thread first and the brand second, with an honest note on what the site does and does not cover.",
            "Removals tracked and reported, not hidden. Reddit's moderation removed a large share, which is the normal cost of the channel; what survives is what compounds.",
        ],
        "results": [
            "The value of the funnel went from $0 to more than $200,000 a year in the first 5 months, with $0 spent: organic marketing only.",
            "ChatGPT is the biggest known source of buyers. Among the readers who click through to a store and whose first source is tracked, more first came from ChatGPT than from Google or any other source.",
            "AI visibility for Peptide Bureau's buyer questions is up more than 300 percent since the campaign began, on the same fixed prompt set.",
            "The brand went from zero presence anywhere to being named and cited, with Reddit as the channel that did the work.",
            "More than 100 comment placements across 60 subreddits, all logged and survival-checked.",
            "The campaign is still running, and the results page is updated as the measurement moves.",
        ],
        "impact": "This is the campaign we point to when a prospect asks whether Reddit can move what AI engines say. It can: the threads the engines already cite are where the change came from, measured on a fixed prompt set from day zero. It also set the removal rates and account rules we apply on every campaign.",
        "fineprint": FINE_OLD + " Funnel value is the yearly value of the funnel, in US dollars. It is not a figure for money received. Buyer sources come from first-source tracking on the site, and a buyer whose source is not known is not counted.",
        "modified": "2026-12-03",
        "updated": "December 2026",
    },
]


def case_page(c):
    stats = "".join('<div class="stat"><b>%s</b><span>%s</span></div>' % (b, t) for b, t in c["stats"])
    strategy = "".join("<li>%s</li>" % x for x in c["strategy"])
    results = "".join("<li>%s</li>" % x for x in c["results"])
    ld = """{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "BreadcrumbList",
      "itemListElement": [
        { "@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.redaccel.com/" },
        { "@type": "ListItem", "position": 2, "name": "Case studies", "item": "https://www.redaccel.com/case-studies/" },
        { "@type": "ListItem", "position": 3, "name": "%(name)s", "item": "https://www.redaccel.com/case-studies/%(slug)s/" }
      ]
    },
    {
      "@type": "Article",
      "headline": "%(title)s",
      "datePublished": "%(published)s",
      "dateModified": "%(modified)s",
      "author": { "@type": "Organization", "name": "Redaccel", "@id": "https://www.redaccel.com/#org" },
      "publisher": { "@id": "https://www.redaccel.com/#org" },
      "mainEntityOfPage": "https://www.redaccel.com/case-studies/%(slug)s/"
    }
  ]
}""" % {"name": c["name"], "slug": c["slug"], "title": c["title"].replace('"', '\\"'), "published": c.get("published", TODAY), "modified": c.get("modified", TODAY)}
    head = _parts.head(c["title"] + " | Redaccel", c["meta"],
                       "https://www.redaccel.com/case-studies/%s/" % c["slug"], og_type="article",
                       og_title=c["title"], jsonld=ld) + "\n"
    body = HEADER + """<main id="main" class="article">
  <div class="shell">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/">redaccel.com</a> <span aria-hidden="true">/</span> <a href="/case-studies/">case studies</a> <span aria-hidden="true">/</span> <span>%(short_l)s</span></nav>
    <article>
    <h1>%(title)s</h1>
    <div class="dateline"><span class="flag">%(flag)s</span> <span>%(period)s</span> <span>%(category)s</span></div>

    <div class="extract">
      <div class="extract-chip"><span class="tag">Extract</span> <span>redaccel.com &middot; case study &middot; %(short)s</span></div>
      <p><mark>%(extract)s</mark></p>
    </div>

    <div class="stat-strip">%(stats)s</div>

    <h2>%(h_objective)s</h2>
    <p>%(objective)s</p>

    <h2>What we did</h2>%(deliverables)s
    <ul>%(strategy)s</ul>

    <h2>%(h_results)s</h2>
    <ul>%(results)s</ul>

    <h2>%(h_impact)s</h2>
    <p>%(impact)s</p>

    <p class="small">%(fineprint)s</p>%(more)s
    </article>

    <aside class="cta-panel" aria-label="Free AI visibility audit">
      <p class="eyebrow">Free AI visibility audit</p>
      <h2>Find out where you stand</h2>
      <p>We run the same measurement for you first, free: which AI engines and which Reddit threads name your competitors and not you.</p>
      <div class="cta-actions">
        <a class="btn btn-primary btn-lg" href="/free-ai-visibility-audit/">Get the free AI visibility audit</a>
        <span class="cta-note">48 hours &middot; no call &middot; no mailing list</span>
      </div>
    </aside>
  </div>
</main>
""" % {
        "short": c["short"], "short_l": c["short"].lower(), "title": c["title"], "period": c["period"], "category": c["category"],
        "extract": c["results"][0] + " " + c["results"][1], "stats": stats, "objective": c["objective"],
        "deliverables": ("\n    <p>Deliverables: %s.</p>" % c["deliverables"]) if c["deliverables"] else "",
        "strategy": strategy, "results": results, "impact": c["impact"],
        "flag": c.get("flag", "Reddit campaign"), "h_objective": c.get("h_objective", "Objective"),
        "h_results": c.get("h_results", "Results"), "h_impact": c.get("h_impact", "Why it worked"),
        "fineprint": c.get("fineprint", FINE_OLD),
        "more": '\n    <p class="small">%s</p>' % c["more"] if c.get("more") else "",
    } + footer(c.get("updated", "September 2026"))
    return head + body


def hub_page():
    rows = "".join(
        '<tr><td><a href="/case-studies/%s/">%s</a></td><td>%s</td><td>%s</td></tr>' % (
            c["slug"], c["name"], c["category"].split(" (")[0], "; ".join(b + " " + t for b, t in c["stats"][:2]))
        for c in CASES)
    cards = "".join(
        """
        <article class="case"%s>
          <span class="case-kicker">%s</span>
          <h3><a href="/case-studies/%s/">%s</a></h3>
          <p>%s</p>
          <div class="case-metric"><b>%s</b><span>%s</span></div>
        </article>""" % (' style="grid-column: 1 / -1"' if i == 0 else "", c["kicker"], c["slug"], c["name"], c["blurb"],
                         c.get("card_metric", c["stats"][0])[0], c.get("card_metric", c["stats"][0])[1])
        for i, c in enumerate(CASES))
    head = _parts.head("Redaccel case studies: AI visibility and Reddit campaigns with the numbers",
                       "Five Redaccel campaigns with the results stated plainly: $300K+ in new annual recurring revenue after a $13K campaign, 3x share of voice in AI answers in a month, a number 1 Google ranking held for over a year, and a site where ChatGPT is the biggest known source of buyers.",
                       "https://www.redaccel.com/case-studies/") + "\n"
    body = HEADER + """<main id="main">
  <section class="page-hero">
    <div class="shell">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="/">redaccel.com</a> <span aria-hidden="true">/</span> <span>case studies</span></nav>
      <h1>Case studies</h1>
      <p class="lede">Client work with the results stated plainly. A client that has not agreed to be named is described by what it sells. The numbers come from the campaign reports and our own daily tracking, and each page says what was measured and over what time.</p>
      <div class="dateline"><span class="flag">Updated December 2026</span> <span>Five campaigns, each led by its best number</span></div>
    </div>
  </section>
  <section class="section">
    <div class="shell">
      <div class="grid grid-2">%(cards)s
      </div>
      <div class="table-wrap">
        <table>
          <caption>Selected campaigns</caption>
          <thead><tr><th scope="col">Client</th><th scope="col">Category</th><th scope="col">Headline result</th></tr></thead>
          <tbody>%(rows)s</tbody>
        </table>
      </div>
      <p class="small">Questions about any of these campaigns go through <a href="/contact/">contact</a>.</p>
      <aside class="cta-panel" aria-label="Free AI visibility audit">
        <p class="eyebrow">Start with the audit</p>
        <h2>See what the engines say about your category</h2>
        <p>Before any contract we measure which sources the AI engines cite in your category and whether you are on them.</p>
        <div class="cta-actions">
          <a class="btn btn-primary btn-lg" href="/free-ai-visibility-audit/">Get the free AI visibility audit</a>
          <span class="cta-note">48 hours &middot; no call &middot; no mailing list</span>
        </div>
      </aside>
    </div>
  </section>
</main>
""" % {"cards": cards, "rows": rows} + footer("December 2026")
    return head + body


for c in CASES:
    write("site/case-studies/%s/index.html" % c["slug"], case_page(c))
write("site/case-studies/index.html", hub_page())

print("built %d case-study pages and the hub" % len(CASES))
