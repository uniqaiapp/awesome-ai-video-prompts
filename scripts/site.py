#!/usr/bin/env python3
"""Build the GitHub Pages site (docs/) from data/ and references/. Stdlib only.

    python3 scripts/site.py          # writes docs/
    python3 scripts/site.py --check  # exits 1 if docs/ is out of date

One source feeds the README, the Markdown pages and this site, so they never disagree.
Static assets (css, js, fonts, images) live in site/ and are copied as they are.
"""
import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import ROOT, MODE_LABEL, load_meta, load_records  # noqa: E402

BASE = "https://uniqaiapp.github.io/awesome-ai-video-prompts/"
REPO = "https://github.com/uniqaiapp/awesome-ai-video-prompts"
HUB = "https://uniqaiapp.github.io/"
UNIQ = "https://uniqai.app"
CAMPAIGN = "awesome-ai-video-prompts"
OUT = os.path.join(ROOT, "docs")
STATIC = os.path.join(ROOT, "site")
POSTHOG_KEY = "phc_AVmhcac2jVRwi9asHEuhzJXnAbQA2hzfUxzWvzjyLPc8"  # public project key (EU), same as uniqai.app

# Page slug for each model key, and the uniqai.app page that matches it.
MODEL_SLUG = {
    "kling-3": "kling-3", "veo-3": "veo-3", "wan-2.5": "wan-2-5", "runway-gen-4": "runway",
    "seedance-2": "seedance", "flux": "flux", "nano-banana": "nano-banana", "gpt-image": "gpt-image",
}
MODEL_UNIQ = {"kling-3": "/models/kling", "veo-3": "/models/veo", "nano-banana": "/models/nano-banana"}
MODE_UNIQ = {"t2v": "/video/text-to-video", "i2v": "/video/image-to-video",
             "t2i": "/image/text-to-image", "i2i": "/image/photo-editor"}
USE_CASE_UNIQ = {"anime": "/video/animation", "portrait": "/video/text-to-video",
                 "stills": "/image/text-to-image", "image-to-video": "/video/image-to-video",
                 "product": "/video/text-to-video", "ads": "/video/text-to-video",
                 "camera-moves": "/video/cinematic", "nature": "/video/cinematic", "action": "/video/cinematic"}
MODE_SHORT = {"t2v": "Text to video", "i2v": "Image to video", "t2i": "Text to image", "i2i": "Image edit"}
# Search phrase per use case, used for the H1 and title of that page.
USE_CASE_H1 = {
    "camera-moves": "AI video prompts for camera moves: push in, orbit, crane, dolly",
    "product": "AI product video prompts: rotations, macro shots and pours",
    "portrait": "AI portrait video prompts: close-ups, natural light, one line of dialogue",
    "nature": "AI nature and landscape video prompts",
    "action": "AI action video prompts: sport, chases and fast motion",
    "ads": "AI video ad prompts: UGC, product reveal and app promo",
    "anime": "Anime AI video prompts for Kling, Wan and Seedance",
    "image-to-video": "Image-to-video prompts: animate a photo without breaking it",
    "stills": "AI image prompts for Flux, Nano Banana and GPT Image",
}
# A distinct intro per use case, written from the prompts on that page.
USE_CASE_LEAD = {
    "camera-moves": "One prompt per camera move: push in, pull back, pan, tilt, orbit, crane, a handheld follow and a Veo dolly with sound. Kling's camera guide asks for one main move per clip with a speed and a stability word, so most entries here are short, single-move shots you can reuse with any subject.",
    "product": "Product shots that hold up in a 5 to 10 second clip: a slow rotation on marble, a sneaker quarter orbit, a macro water drop on a perfume bottle, a coffee pour with sound on Veo and a two-shot watch sequence on Seedance. The product stays the subject and the camera does one thing.",
    "portrait": "People on camera without the plastic look: a studio blink and smile, a golden-hour push in, a dancer on a forward track, a face behind a rainy window and a Veo portrait that speaks one line. Each prompt names the light and keeps the motion small, which is what keeps skin and faces stable.",
    "nature": "Landscapes and weather: a mountain lake at sunrise, an autumn pond, a coastal dune, a tide pool in macro and a thunderstorm with sound on Veo. Nature clips forgive a lot, so these prompts spend their words on light and one slow camera move.",
    "action": "Fast subjects in short clips: a cyclist in the rain, a skateboarder low-angle pass, a horse on a beach, a wok flame and a two-shot alley chase on Seedance. The camera tracks or stays still so the motion reads clearly instead of smearing.",
    "ads": "Ad-shaped clips you can cut into a spot: a UGC-style handheld product talk on Veo (with a disclosure line), a vertical product reveal, a three-beat app promo on Seedance and a slow-motion fabric shot with space left for a logo.",
    "anime": "Anime looks for video models: a rainy street with a slow pan, a mecha hangar tilt, wind and hair on a rooftop and a two-character reaction shot on Seedance. The prompts name the style once and keep the motion simple so the line art holds.",
    "image-to-video": "Prompts for animating a photo you already have: a portrait that blinks, clouds over a landscape, steam over a table, city lights and a product quarter turn with sound. Image-to-video prompts describe only the motion, because the picture already fixes subject and style.",
    "stills": "Image prompts for Flux, Nano Banana and GPT Image: editorial and beauty portraits with real skin, a black-and-white study, a neon night shot, a catalogue product photo and two photo edits that change one thing and keep the face. Seven of them were rendered on GPT Image for the UniqAI site.",
}
# Which models have a cited vendor prompt guide (see references/model-notes.md).
GUIDE_NOTE = {
    "kling-3": "following Kuaishou's own text-to-video and camera guides",
    "veo-3": "following Google's Veo prompt guide",
    "seedance-2": "built around ByteDance's multi-shot description of Seedance",
    "wan-2.5": "fitted to Alibaba's published Wan 2.5 limits (fixed 5 s clips, audio supported); Alibaba gives no prompt-writing guide",
    "runway-gen-4": "written to general practice; no Runway guide is cited because its help centre refused the fetch",
    "flux": "written as photography briefs; no vendor guide is cited",
    "nano-banana": "written as photography briefs and plain-language edits; no vendor guide is cited",
    "gpt-image": "written as photography briefs; no vendor guide is cited",
}
USE_CASE_TITLE = {  # short <title> per use case, under ~60 characters with the suffix
    "camera-moves": "Camera Move Prompts for AI Video",
    "product": "AI Product Video Prompts",
    "portrait": "AI Portrait Video Prompts",
    "nature": "AI Nature and Landscape Video Prompts",
    "action": "AI Action Video Prompts",
    "ads": "AI Video Ad Prompts",
    "anime": "Anime AI Video Prompts",
    "image-to-video": "Image-to-Video Prompts",
    "stills": "AI Image Prompts for Flux, Nano Banana, GPT",
}


def short(name):
    """'Nano Banana (Gemini image)' -> 'Nano Banana', 'Runway Gen-4 family' -> 'Runway Gen-4'."""
    return re.sub(r"\s*\(.*?\)|\s+family$", "", name)


TOOLS = [  # other uniqaiapp tools, shown in "More free tools"
    ("video-director", "Idea to shot list", "Turn a one-line idea into a timed, shot-by-shot prompt for Kling, Veo and other video models."),
    ("ugc-ad-director", "UGC ad scripts", "Product and audience in, a hook, beats, captions and image-to-video prompts out."),
    ("no-plastic", "Natural AI portraits", "Prompt rules and a checker that keep AI portraits from looking plastic."),
    ("ai-video-pricing", "AI video prices", "Price per second and per clip for AI video models, with a source and date on every row."),
    ("deslop-ru", "Russian AI-text cleaner", "Find and rewrite the phrases that make Russian text sound machine-written."),
    ("suno-producer", "Suno song producer", "Structure, tags and style lines for Suno songs."),
]


def esc(s):
    return html.escape(str(s), quote=True)


def utm(path, medium="pages", content=None):
    q = "utm_source=github&utm_medium=%s&utm_campaign=%s" % (medium, CAMPAIGN)
    if content:
        q += "&utm_content=" + content
    return UNIQ + path + ("&" if "?" in path else "?") + q


def md_inline(s):
    """Tiny Markdown subset used in references and the README FAQ: code, bold, links."""
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s/blob/main/%s" rel="noopener">%s</a>' % (REPO, m.group(2).replace("&amp;", "&"), m.group(1)), s)
    return s


def md_block(text):
    """Paragraphs and '- ' lists, enough for model-notes.md and the FAQ answers."""
    out = []
    fences = []
    text = re.sub(r"```\w*\n(.*?)\n```", lambda m: fences.append(m.group(1)) or "\x00%d\x00" % (len(fences) - 1), text.strip(), flags=re.S)
    for para in re.split(r"\n\s*\n", text):
        fm = re.fullmatch(r"\s*\x00(\d+)\x00\s*", para)
        if fm:
            out.append("<pre>%s</pre>" % esc(fences[int(fm.group(1))]))
            continue
        lines = [l.strip() for l in para.splitlines() if l.strip()]
        if lines and all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join("<li>%s</li>" % md_inline(l[2:]) for l in lines) + "</ul>")
        elif lines:
            out.append("<p>%s</p>" % md_inline(" ".join(lines)))
    return "\n".join(out)


def model_notes():
    """Sections of references/model-notes.md keyed by model key."""
    with open(os.path.join(ROOT, "references", "model-notes.md"), encoding="utf-8") as f:
        text = f.read()
    heads = {"Kling 3.0": ["kling-3"], "Veo 3": ["veo-3"], "Wan 2.5": ["wan-2.5"],
             "Runway Gen-4 family": ["runway-gen-4"], "Seedance 2.x": ["seedance-2"],
             "Image models (Flux, Nano Banana, GPT Image)": ["flux", "nano-banana", "gpt-image"]}
    out = {}
    for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.S | re.M):
        for key in heads.get(m.group(1).strip(), []):
            out[key] = m.group(2).strip()
    return out


def readme_section(name):
    """(question, answer) pairs from the <details> blocks of one README section."""
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^## %s\n(.*?)(?=^## )" % re.escape(name), text, re.S | re.M)
    return [(d.group(1).strip(), d.group(2).strip()) for d in
            re.finditer(r"<summary><b>(.+?)</b></summary>\s*(.*?)\s*</details>", m.group(1) if m else "", re.S)]


def readme_faq():
    return readme_section("FAQ")


# ---------------------------------------------------------------- page chrome

ART = ('<div class="hero-art"><img src="assets/hero.webp" srcset="assets/hero-720.webp 720w, assets/hero.webp 1200w" '
       'sizes="(max-width: 760px) 100vw, 62vw" width="1200" height="800" alt="A creator desk at night with a video timeline on screen" '
       'fetchpriority="high"></div>')


def head(title, desc, path, jsonld, prefix):
    url = BASE + path
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="UniqAI open source">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{b}og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b1113">
<link rel="icon" href="{p}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{p}assets/fonts/Geist-Variable.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{p}site.css">
<link rel="alternate" type="text/plain" href="{b}llms.txt" title="llms.txt">
<script type="application/ld+json">{j}</script>
</head>
""".format(t=esc(title), d=esc(desc), u=url, b=BASE, p=prefix, j=json.dumps(jsonld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


def header(prefix, current):
    links = [("", "All prompts"), ("kling-3/", "Kling 3.0"), ("veo-3/", "Veo 3"), ("use-case/image-to-video/", "Image to video")]
    nav = "".join('<a href="{p}{h}"{c}>{l}</a>'.format(p=prefix, h=h, l=l, c=' aria-current="page"' if h == current else "") for h, l in links)
    return """<header class="top"><div class="wrap top-in">
<a class="brand" href="{hub}" aria-label="UniqAI open-source tools"><img src="{p}assets/wordmark.svg" alt="UniqAI" width="96" height="28"><span>open source</span></a>
<nav class="nav" aria-label="Sections">{nav}<a href="{repo}" rel="noopener">GitHub</a></nav>
<a class="btn btn-sm" href="{cta}" data-out="header">Make a video</a>
</div></header>
""".format(p=prefix, nav=nav, repo=REPO, hub=HUB, cta=esc(utm("/video", content="header")))


BROWSE = []  # (href, label) filled in build()


def footer(prefix):
    browse = "".join('<a href="{p}{h}">{l}</a>'.format(p=prefix, h=h, l=esc(l)) for h, l in BROWSE)
    tools = "".join(
        '<li><a href="https://github.com/uniqaiapp/{n}" rel="noopener"><strong>{t}</strong><span>{d}</span></a></li>'.format(n=n, t=esc(t), d=esc(d))
        for n, t, d in TOOLS)
    return """<nav class="browse wrap" aria-label="Browse prompts"><h2>Browse by model and use case</h2><p>{browse}</p></nav>
<section class="more wrap" aria-labelledby="more-h">
<h2 id="more-h">More free tools from UniqAI</h2>
<ul class="tools">{tools}
<li><a href="https://github.com/hablamusic" rel="noopener"><strong>HablaMusic</strong><span>Sister project: free AI music and DJ tools (Suno prompts, BPM and key finder).</span></a></li>
</ul></section>
<footer class="foot"><div class="wrap foot-in">
<p><strong>UniqAI</strong> makes AI video, image and chat tools at <a href="{home}" data-out="footer">uniqai.app</a>. This gallery is open source: prompts and data under CC BY 4.0, code under MIT, on <a href="{repo}" rel="noopener">GitHub</a>.</p>
<p>Curated by <a href="https://www.roimobi.com/?utm_source=github&amp;utm_medium=pages&amp;utm_campaign={c}" rel="noopener">Vlad Yasinski</a> · <a href="https://www.linkedin.com/in/vlad-yasinski-ua5er/" rel="noopener">LinkedIn</a> · <a href="https://t.me/ua5er" rel="noopener">Telegram</a></p>
</div></footer>
<script>window.UQ={{key:"{ph}",repo:"{c}"}};</script>
<script src="{p}site.js" defer></script>
</body></html>
""".format(browse=browse, tools=tools, home=esc(utm("/", content="footer")), repo=REPO, c=CAMPAIGN, ph=POSTHOG_KEY, p=prefix)


def uniq_path(r):
    m = r["models"][0]
    return MODEL_UNIQ.get(m) or MODE_UNIQ[r["mode"]]


def card(r, meta, prefix):
    models = "".join('<a class="tag tag-model{c}" href="{p}{s}/"{t}>{n}</a>'.format(
        p=prefix, s=MODEL_SLUG[m], n=esc(short(meta["models"][m]["name"])),
        c=" tag-primary" if i == 0 else "", t=' title="Written for this model"' if i == 0 else ' title="Also fits"')
        for i, m in enumerate(r["models"]))
    specs = [MODE_SHORT[r["mode"]]]
    if r.get("duration_s"):
        specs.append("%d s" % r["duration_s"])
    specs.append(r["aspect"])
    if r["rendered_on"]:
        ro = r["rendered_on"][0]
        render = '<p class="render ok"><span class="dot"></span>Rendered on {m}, {d}: {res}</p>'.format(
            m=esc(meta["models"][ro["model"]]["name"]), d=esc(ro["date"]), res=esc(ro["result"]))
    else:
        render = '<p class="render"><span class="dot"></span>Written for the model, no render reported yet</p>'
    search = " ".join([r["title"], r["prompt"], " ".join(r["tags"]), r["use_case"]]).lower()
    return """<article class="card" id="{id}" data-models="{dm}" data-mode="{mode}" data-uc="{uc}" data-q="{q}">
<div class="card-top">{models}<span class="spec">{specs}</span></div>
<h3><a href="#{id}">{title}</a></h3>
<div class="prompt"><pre>{prompt}</pre></div>
<div class="actions"><button class="btn btn-copy" type="button" data-copy="{id}">Copy prompt</button><a class="btn btn-ghost" href="{uq}" data-out="card">{cta}</a></div>
<details class="why"><summary>Why it works</summary><p>{why}</p></details>
{render}
</article>""".format(id=r["id"], dm=" ".join(r["models"]), mode=r["mode"], uc=r["use_case"], q=esc(search),
                     models=models, specs=esc(" · ".join(specs)), title=esc(r["title"]), prompt=esc(r["prompt"]),
                     why=esc(r["why"]), render=render, uq=esc(utm(uniq_path(r), content="card")), cta=esc("Make it with " + short(meta["models"][r["models"][0]]["name"]) if r["models"][0] in MODEL_UNIQ else "Try a similar shot on UniqAI"))


def filters(records, meta, show_models=True):
    used_m = [m for m in meta["models"] if any(m in r["models"] for r in records)]
    used_uc = [u for u in meta["use_cases"] if any(r["use_case"] == u for r in records)]
    used_mode = [k for k in MODE_SHORT if any(r["mode"] == k for r in records)]
    chips = lambda group, items: "".join('<button type="button" class="chip" data-f="{g}" data-v="{v}" aria-pressed="false">{l}</button>'.format(g=group, v=v, l=esc(l)) for v, l in items)
    rows = ['<label class="search"><span class="sr">Search prompts</span><input type="search" id="q" placeholder="Search: drone, rain, product, dialogue..." autocomplete="off"></label>']
    if show_models and len(used_m) > 1:
        rows.append('<div class="chips" role="group" aria-label="Model">%s</div>' % chips("model", [(m, meta["models"][m]["name"]) for m in used_m]))
    if len(used_mode) > 1:
        rows.append('<div class="chips" role="group" aria-label="Mode">%s</div>' % chips("mode", [(k, MODE_SHORT[k]) for k in used_mode]))
    if len(used_uc) > 1:
        rows.append('<div class="chips" role="group" aria-label="Use case">%s</div>' % chips("uc", [(u, meta["use_cases"][u]) for u in used_uc]))
    return '<div class="filters" id="prompts">%s<p class="count" aria-live="polite"><span id="shown">%d</span> of %d prompts</p></div>' % ("".join(rows), len(records), len(records))


def faq_html(faq):
    return '<section class="faq wrap" aria-labelledby="faq-h"><h2 id="faq-h">Questions</h2>%s</section>' % "".join(
        '<details><summary>{q}</summary>{a}</details>'.format(q=md_inline(q), a=md_block(a)) for q, a in faq)


def breadcrumb(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p} for i, (n, p) in enumerate(items)]}


def itemlist(records, path):
    return {"@type": "ItemList", "numberOfItems": len(records), "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "url": BASE + path + "#" + r["id"], "name": r["title"]} for i, r in enumerate(records)]}


def org():
    return {"@type": "Organization", "@id": UNIQ + "/#org", "name": "UniqAI", "url": UNIQ + "/",
            "logo": UNIQ + "/icon-512.png", "sameAs": ["https://github.com/uniqaiapp"]}


def page(path, title, desc, h1, lead, records, meta, extra_top="", extra_bottom="", crumbs=None, faq=None,
         current="", hero=False, cta=None, show_models=True):
    prefix = "../" * path.count("/")
    graph = [org(),
             {"@type": "CollectionPage", "@id": BASE + path + "#page", "url": BASE + path, "name": title, "description": desc,
              "inLanguage": "en", "isPartOf": {"@type": "WebSite", "name": "UniqAI open-source tools", "url": HUB},
              "publisher": {"@id": UNIQ + "/#org"}, "license": "https://creativecommons.org/licenses/by/4.0/",
              "dateModified": meta["updated"], "author": {"@type": "Person", "name": "Vlad Yasinski", "url": "https://www.roimobi.com/", "sameAs": ["https://www.linkedin.com/in/vlad-yasinski-ua5er/", "https://github.com/ua5er"]}, "mainEntity": itemlist(records, path)},
             breadcrumb(crumbs or [("AI video prompts", "")])]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": re.sub(r"<[^>]+>", "", md_inline(q)),
             "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", md_block(a))}} for q, a in faq]})
    cta = cta or ("/video", "Make a video on UniqAI")
    crumb_html = ""
    if crumbs and len(crumbs) > 1:
        crumb_html = '<nav class="crumbs" aria-label="Breadcrumb">%s</nav>' % " / ".join(
            '<a href="%s%s">%s</a>' % (prefix, p, esc(n)) if i < len(crumbs) - 1 else '<span>%s</span>' % esc(n) for i, (n, p) in enumerate(crumbs))
    hero_cls = "hero hero-img" if hero else "hero"
    body = """<body>
<a class="skip" href="#prompts">Skip to prompts</a>
{header}
<main>
<section class="{hc}">{art}<div class="wrap hero-in">
{crumbs}
<p class="pill"><span class="dot"></span>free · open source · CC BY 4.0</p>
<h1>{h1}</h1>
<p class="lead">{lead}</p>
<p class="byline">Updated {upd} · Curated by <a href="https://www.linkedin.com/in/vlad-yasinski-ua5er/" rel="noopener">Vlad Yasinski</a> · Open source on <a href="{repo}" rel="noopener">GitHub</a></p>
<div class="hero-cta"><a class="btn" href="#prompts">Browse {n} prompts</a><a class="btn btn-ghost" href="{cta}" data-out="hero">{ctal}</a></div>
</div></section>
{top}
<section class="gallery wrap" aria-label="Prompts">
{filters}
<div class="grid" id="grid">
{cards}
</div>
<p class="empty" id="empty" hidden>No prompt matches. Clear a filter or try another word.</p>
</section>
{bottom}
{faq}
</main>
""".format(header=header(prefix, current), hc=hero_cls, art=ART if hero else "", crumbs=crumb_html, h1=esc(h1), lead=lead, n=len(records), upd=esc(meta["updated"]), repo=REPO,
           cta=esc(utm(cta[0], content="hero")), ctal=esc(cta[1]), top=extra_top, filters=filters(records, meta, show_models),
           cards="\n".join(card(r, meta, prefix) for r in records), bottom=extra_bottom, faq=faq_html(faq) if faq else "")
    return head(title, desc, path, {"@context": "https://schema.org", "@graph": graph}, prefix) + body + footer(prefix)


def stats_block(records, meta, prefix):
    cells = []
    for m, info in meta["models"].items():
        n = sum(1 for r in records if m in r["models"])
        if n:
            cells.append('<a class="stat" href="{p}{s}/"><b>{n}</b><span>{name}</span></a>'.format(p=prefix, s=MODEL_SLUG[m], n=n, name=esc(info["name"])))
    rendered = sum(1 for r in records if r["rendered_on"])
    return """<section class="wrap intro">
<p class="answer"><strong>What this is:</strong> {n} AI video and image prompts, each written for a named primary model (Kling 3.0, Veo 3, Wan 2.5, Runway Gen-4, Seedance 2.x, Flux, Nano Banana, GPT Image). The Kling, Veo and Seedance prompts follow the vendor's own guide, cited with the date it was checked; Runway, Wan and the image models have no cited prompt guide, and the pages say so. Every prompt shows its mode, clip length and aspect ratio and a short note on why the structure works. {rendered} of them have a reported render; the rest say so plainly. Copy a prompt, change the subject, keep the structure.</p>
<div class="stats">{cells}</div>
</section>""".format(n=len(records), rendered=rendered, cells="".join(cells))


def examples_block():
    ex = [e for e in readme_section("Examples") if "Before" in e[1]][:3]
    if not ex:
        return ""
    return """<section class="examples wrap" aria-labelledby="ex-h">
<h2 id="ex-h">Before and after: what a model-ready prompt changes</h2>
<div class="ex-grid">%s</div></section>""" % "".join(
        '<article class="ex"><h3>%s</h3>%s</article>' % (md_inline(q), md_block(a)) for q, a in ex)


def guide_block(key, notes, meta):
    if key not in notes:
        return ""
    name = short(meta["models"][key]["name"])
    uq = MODEL_UNIQ.get(key) or ("/video/text-to-video" if meta["models"][key]["kind"] == "video" else "/image/text-to-image")
    return """<section class="guide wrap" aria-labelledby="guide-h">
<h2 id="guide-h">How {name} reads a prompt</h2>
<div class="prose">{body}</div>
<p class="guide-cta"><a class="btn btn-ghost" href="{u}" data-out="guide">Try these on UniqAI</a></p>
</section>""".format(name=esc(name), body=md_block(notes[key]), u=esc(utm(uq, content="guide-" + MODEL_SLUG[key])))


def build():
    meta = load_meta()
    records = load_records()
    notes = model_notes()
    faq = readme_faq()
    pages = {}
    BROWSE[:] = [(s + "/", short(meta["models"][k]["name"]) + " prompts") for k, s in MODEL_SLUG.items() if any(k in r["models"] for r in records)]
    BROWSE.extend(("use-case/%s/" % uc, USE_CASE_TITLE[uc].replace("AI Video ", "").replace(" for AI Video", "")) for uc in meta["use_cases"] if any(r["use_case"] == uc for r in records))

    pages[""] = page(
        "", "AI Video Prompts for Kling 3.0, Veo 3, Wan and Seedance | UniqAI",
        "%d copy-ready AI video prompts for Kling 3.0, Veo 3, Wan 2.5, Runway and Seedance, plus image prompts. Filter by model and use case, see why each one works." % len(records),
        "AI video prompts for Kling 3.0, Veo 3, Wan, Runway and Seedance",
        "Copy-ready prompts for text-to-video and image-to-video. Each is written for a primary model, following that vendor's prompt guide where one exists. Filter by model or shot, copy, and change the subject.",
        records, meta, extra_top=stats_block(records, meta, ""), extra_bottom=examples_block(), faq=faq, hero=True)

    for key, slug in MODEL_SLUG.items():
        rs = [r for r in records if key in r["models"]]
        if not rs:
            continue
        name = short(meta["models"][key]["name"])
        kind = meta["models"][key]["kind"]
        modes = sorted({r["mode"] for r in rs})
        mode_words = " and ".join(MODE_LABEL[m] for m in modes)
        what = "video" if kind == "video" else "image"
        pages[slug + "/"] = page(
            slug + "/", "%s Prompts: %d %s Examples With Settings | UniqAI" % (name, len(rs), "Video" if kind == "video" else "Image"),
            "%d %s prompts (%s), %s. Settings and a note on why each works. Free, open source." % (len(rs), name, mode_words, GUIDE_NOTE[key].split(";")[0]),
            "%s prompts" % name,
            "%d %s prompts for %s, %s. Each one lists %s, aspect ratio and why the structure works." % (
                len(rs), what, esc(mode_words), esc(GUIDE_NOTE[key]), "clip length" if kind == "video" else "mode"),
            rs, meta, extra_top=guide_block(key, notes, meta), current=slug + "/",
            crumbs=[("AI video prompts", ""), (name + " prompts", slug + "/")],
            cta=(MODEL_UNIQ.get(key, "/video/text-to-video" if kind == "video" else "/image/text-to-image"),
                 "Make it on UniqAI"), show_models=False)

    for uc, label in meta["use_cases"].items():
        rs = [r for r in records if r["use_case"] == uc]
        if not rs:
            continue
        path = "use-case/%s/" % uc
        h1 = USE_CASE_H1[uc]
        pages[path] = page(
            path, "%s: %d Examples | UniqAI" % (USE_CASE_TITLE[uc], len(rs)),
            "%d %s prompts for AI video and image models, with the model each is written for, settings and why it works." % (len(rs), label.lower()),
            h1, esc(USE_CASE_LEAD[uc]),
            rs, meta, current=path, crumbs=[("AI video prompts", ""), (label, path)], cta=(USE_CASE_UNIQ[uc], "Make it on UniqAI"))

    pages["404.html"] = None
    return meta, records, pages


def llms_txt(meta, records, pages):
    lines = ["# AI video prompts (UniqAI, open source)", "",
             "> %d prompts for AI video and image models (Kling 3.0, Veo 3, Wan 2.5, Runway Gen-4, Seedance 2.x, Flux, Nano Banana, GPT Image). Each record names the model it is written for, the mode (text-to-video, image-to-video, text-to-image, image edit), clip length, aspect ratio and why the structure works. 'Written for' is separate from 'rendered on': only %d records have a reported render. License CC BY 4.0, attribution \"UniqAI, %s\"." % (len(records), sum(1 for r in records if r["rendered_on"]), REPO),
             "", "## Pages", "", "- [All prompts](%s): searchable gallery" % BASE]
    for key, slug in MODEL_SLUG.items():
        if slug + "/" in pages:
            lines.append("- [%s prompts](%s%s/)" % (meta["models"][key]["name"], BASE, slug))
    for uc, label in meta["use_cases"].items():
        lines.append("- [%s](%suse-case/%s/)" % (label, BASE, uc))
    lines += ["", "## Data", "",
              "- [Raw JSON on GitHub](%s/tree/main/data/prompts): one file per use case, schema in data/schema.json" % REPO,
              "- [How each model reads a prompt](%s/blob/main/references/model-notes.md): vendor guides with check dates" % REPO,
              "", "## Make the video", "",
              "- [UniqAI video generator](%s/video): text-to-video and image-to-video in the browser" % UNIQ,
              "- [UniqAI models](%s/models): Kling, Veo, Nano Banana and others" % UNIQ, ""]
    return "\n".join(lines)


def sitemap(pages, meta):
    urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod></url>" % (BASE, p, meta["updated"]) for p in pages if not p.endswith(".html"))
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls


def not_found():
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found | UniqAI AI video prompts</title><meta name="robots" content="noindex"><link rel="stylesheet" href="/awesome-ai-video-prompts/site.css"></head>
<body><main class="wrap" style="padding:20vh 0"><h1>Page not found</h1><p class="lead">The prompt gallery is here: <a href="/awesome-ai-video-prompts/">AI video prompts</a>.</p></main></body></html>
"""


def render_all():
    meta, records, pages = build()
    files = {}
    for path, content in pages.items():
        if path == "404.html":
            files["404.html"] = not_found()
        else:
            files[path + "index.html"] = content
    files["llms.txt"] = llms_txt(meta, records, pages)
    files["sitemap.xml"] = sitemap(pages, meta)
    files[".nojekyll"] = ""
    return files


def main():
    files = render_all()
    check = "--check" in sys.argv
    stale = []
    for rel, content in files.items():
        dst = os.path.join(OUT, rel)
        old = open(dst, encoding="utf-8").read() if os.path.exists(dst) else None
        if old != content:
            stale.append(rel)
            if not check:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, "w", encoding="utf-8") as f:
                    f.write(content)
    for dirpath, _, names in os.walk(STATIC):
        for n in names:
            src = os.path.join(dirpath, n)
            rel = os.path.relpath(src, STATIC)
            dst = os.path.join(OUT, rel)
            if not os.path.exists(dst) or open(src, "rb").read() != open(dst, "rb").read():
                stale.append(rel)
                if not check:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copyfile(src, dst)
    if check:
        if stale:
            print("docs/ is out of date, run: python3 scripts/site.py\n  " + "\n  ".join(stale))
            return 1
        print("docs/ up to date (%d generated files)" % len(files))
        return 0
    print("wrote %d files to docs/" % len(stale))
    return 0


if __name__ == "__main__":
    sys.exit(main())
