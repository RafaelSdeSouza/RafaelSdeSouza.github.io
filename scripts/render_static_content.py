#!/usr/bin/env python3
"""Render visitor-facing static HTML from the canonical JSON content records."""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
VISITOR_PAGES = (
    "gallery.html",
    "cv.html",
    "methods.html", "leadership.html", "talks.html", "impact.html",
    "index.html", "programme.html", "line-profiles.html", "sconce.html", "radialpaths.html", "spectropath.html", "sagui.html", "capivara.html", "research.html", "contributions.html", "publications.html",
    "software.html", "coin.html", "people.html", "writing.html", "about.html",
    "contact.html",
)
PAGE_KEYS = {
    "gallery.html":"gallery",
    "cv.html":"cv",
    "methods.html":"research",
    "leadership.html":"about", "talks.html":"talks", "impact.html":"research",
    "index.html": "home",
    "line-profiles.html": "research",
    "sconce.html": "research",
    "radialpaths.html": "research",
    "spectropath.html": "research",
    "capivara.html": "research",
    "sagui.html": "research",
    "programme.html": "programme",
    "research.html": "research",
    "contributions.html": "contributions",
    "publications.html": "publications",
    "software.html": "software",
    "coin.html": "coin",
    "people.html": "people",
    "writing.html": "writing",
    "about.html": "about",
    "contact.html": "contact",
}


def load(name: str) -> object:
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def slugify(value: object) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return slug or "record"


def attrs(**values: object) -> str:
    return "".join(
        f' {name.rstrip("_").replace("_", "-")}="{esc(value)}"'
        for name, value in values.items() if value is not None
    )


def links(items: list[dict], *, classes: str = "link-line", aria_label: str | None = None) -> str:
    body = "".join(
        f'<a{attrs(href=item["url"], class_=item.get("class"))}>{esc(item["label"])}</a>'
        for item in items
    )
    label = f' aria-label="{esc(aria_label)}"' if aria_label else ""
    return f'<nav class="{classes}"{label}>{body}</nav>' if items else ""


def paragraphs(items: list[str], *, raw: bool = False) -> str:
    return "".join(f"<p>{item if raw else esc(item)}</p>" for item in items)


def cited_text(value: object, titles: list[str] | None = None) -> str:
    """Escape inline prose while allowing explicitly listed work titles as citations."""
    rendered = esc(value)
    for title in titles or []:
        escaped_title = esc(title)
        rendered = rendered.replace(escaped_title, f"<cite>{escaped_title}</cite>")
    return rendered


def year_range(record: dict) -> str:
    """Return an explicit display range, or derive one from start/end fields."""
    if record.get("years"):
        return str(record["years"])
    start = record.get("start")
    end = record.get("end")
    if start in (None, ""):
        return ""
    if end in (None, ""):
        return f"{start}–present"
    if str(start) == str(end):
        return str(start)
    return f"{start}–{end}"


def replace_generated(path: Path, key: str, body: str, *, check: bool) -> None:
    start = f"<!-- generated:{key}:start -->"
    end = f"<!-- generated:{key}:end -->"
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(rf"{re.escape(start)}.*?{re.escape(end)}", re.DOTALL)
    if not pattern.search(text):
        raise SystemExit(f"{path.name}: missing generated block {key}")
    replacement = (
        f"{start}\n"
        f"<!-- GENERATED FROM content/{key}.json. DO NOT EDIT THIS SECTION DIRECTLY. -->\n"
        f"{body.rstrip()}\n{end}"
    )
    rendered = pattern.sub(lambda _: replacement, text, count=1)
    if check:
        if rendered != text:
            raise SystemExit(f"{path.name}: generated {key} block is stale; run make update")
    elif rendered != text:
        path.write_text(rendered, encoding="utf-8")


def replace_main(
    path: Path,
    key: str,
    body: str,
    *,
    check: bool,
    source: str | None = None,
) -> None:
    text = path.read_text(encoding="utf-8")
    start = f"<!-- generated:{key}:start -->"
    end = f"<!-- generated:{key}:end -->"
    origin = "assets/cv/cv.json" if key == "cv-reader" else f"content/{source or key}.json"
    generated = (
        f"{start}\n"
        f"<!-- GENERATED FROM {origin}. DO NOT EDIT THIS SECTION DIRECTLY. -->\n"
        f"{body.rstrip()}\n{end}"
    )
    if start in text:
        updated, count = re.subn(
            rf"{re.escape(start)}.*?{re.escape(end)}",
            lambda _: generated,
            text,
            count=1,
            flags=re.DOTALL,
        )
    else:
        updated, count = re.subn(
            r"(<main\b[^>]*>).*?(</main>)",
            lambda match: f"{match.group(1)}\n{generated}\n{match.group(2)}",
            text,
            count=1,
            flags=re.DOTALL,
        )
    if count != 1:
        raise SystemExit(f"{path.name}: missing or duplicate main region")
    if check:
        if updated != text:
            raise SystemExit(f"{path.name}: generated {key} page is stale; run make update")
    elif updated != text:
        path.write_text(updated, encoding="utf-8")


def global_header(site: dict, current: str) -> str:
    nav_items = []
    for item in site["navigation"]:
        current_attr = ' aria-current="page"' if item["page"] == current or (item["page"] == "programme" and current in ("research","contributions")) else ""
        nav_items.append(
            f'<a href="{esc(item["url"])}"{current_attr}>{esc(item["label"])}</a>'
        )
    nav = "".join(nav_items)
    return f'''<header class="site-header frame grid">
<a class="slot site-name" style="--col:1;--span:3;--tcol:1;--tspan:3;--mcol:1;--mspan:3" href="index.html" aria-label="Rafael S. de Souza, home"><img src="assets/images/favicon.png" alt="" width="48" height="48"><span>{esc(site["name"])}</span></a>
<button class="slot nav-toggle" style="--col:12;--span:1;--tcol:8;--tspan:1;--mcol:4;--mspan:1" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
<nav class="slot site-nav" style="--col:6;--span:7;--tcol:4;--tspan:5;--mcol:1;--mspan:4" id="site-nav" aria-label="Primary">{nav}</nav>
</header>'''


def global_footer(site: dict, profile: dict) -> str:
    resolved = []
    for item in site["footer_links"]:
        resolved.append({
            "label": item["label"],
            "url": item.get("url") or profile["links"][item["profile_key"]],
        })
    nav = "".join(f'<a href="{esc(item["url"])}">{esc(item["label"])}</a>' for item in resolved)
    return f'''<footer class="site-footer frame grid">
<p class="slot" style="--col:1;--span:3;--tcol:1;--tspan:3;--mcol:1;--mspan:4">{esc(site["name"])}</p>
<nav class="slot link-line" style="--col:7;--span:6;--tcol:4;--tspan:5;--mcol:1;--mspan:4" aria-label="Scholarly profiles">{nav}</nav>
</footer>'''


def replace_chrome(path: Path, site: dict, profile: dict, *, check: bool) -> None:
    text = path.read_text(encoding="utf-8")
    current = PAGE_KEYS[path.name]
    for key, tag, markup in (
        ("site-header", "header", global_header(site, current)),
        ("site-footer", "footer", global_footer(site, profile)),
    ):
        start = f"<!-- generated:{key}:start -->"
        end = f"<!-- generated:{key}:end -->"
        generated = (
            f"{start}\n<!-- GENERATED FROM content/site.json. DO NOT EDIT DIRECTLY. -->\n"
            f"{markup}\n{end}"
        )
        if start in text:
            text, count = re.subn(
                rf"{re.escape(start)}.*?{re.escape(end)}",
                lambda _: generated,
                text,
                count=1,
                flags=re.DOTALL,
            )
        else:
            text, count = re.subn(
                rf"<{tag}\b[^>]*class=\"[^\"]*site-{key.split('-')[1]}[^\"]*\"[^>]*>.*?</{tag}>",
                lambda _: generated,
                text,
                count=1,
                flags=re.DOTALL,
            )
        if count != 1:
            raise SystemExit(f"{path.name}: missing or duplicate {key}")
    original = path.read_text(encoding="utf-8")
    if check:
        if text != original:
            raise SystemExit(f"{path.name}: global site chrome is stale; run make update")
    elif text != original:
        path.write_text(text, encoding="utf-8")


def explorer_index():
    tools = {p["name"]:p for p in load("software.json")["published"]}
    methods = [("SAGUI","sagui","JWST photometry"),
               ("CAPIVARA","capivara","MaNGA spectra"),
               ("RadialPaths","radialpaths","JADES profiles"),
               ("spectropath","spectropath","MaNGA velocities"),
               ("SCONCE-SCMS","sconce","The 3D cosmic web")]
    entries=[]
    for name,slug,label in methods:
        p=tools[name]
        guide=esc(p["getting_started_url"])
        tag='<span class="preprint-label">arXiv preprint</span>' if "arXiv" in p["status"] else ""
        entries.append(f"""<div><a href="{slug}.html" class="method-entry"><img width="53" height="53" alt="" src="assets/images/marks/{slug}.svg"><b>{name.split("-")[0]}</b><span>{label}</span></a><a href="{guide}" class="manual" aria-label="{name} · {p["tutorial_label"]}">{p["tutorial_label"]}</a>{tag}</div>""")
    return "".join(entries)

def render_home(data, programme, publication_count):
    person, study, book = data["identity"], data["study"], data["book"]
    fig = study['figure']
    work = next(w for w in load('writing.json')['works'] if w.get('id')==data['featured_writing_id'])
    art = person['art']
    tagline, separator, remainder = person['biography'].partition('. ')
    biography = f'<strong>{esc(tagline + ".")}</strong> {esc(remainder)}' if separator else esc(person['biography'])
    highlights = ''.join(f'<a href="{esc(story["url"])}"><span class="kicker">{esc(story["label"])}</span><h2>{esc(story["title"])}</h2><p>{esc(story["body"])}</p></a>' for story in data["features"])
    programme_links = ''.join(f"""<a href="programme.html#{group['slug']}" class="discipline"><img src="assets/images/observatory/{group['diagram']}.svg" width="280" height="136" alt=""><h3>{esc(group['title'])}</h3><p>{esc(group['short'])}</p></a>""" for group in programme['groups'])
    plates, notes = [], []
    gallery = data['gallery']
    for i, slide in enumerate(gallery):
        priority = 'high' if i == 0 else 'low'
        off = '' if i == 0 else ' hidden'
        plates.append(f'''<img class="sky-plate" src="assets/images/observatory/{esc(slide["slug"])}.webp" srcset="assets/images/observatory/{esc(slide["slug"])}-small.webp 1120w, assets/images/observatory/{esc(slide["slug"])}.webp 2256w" sizes="(max-width: 680px) 150vw, 88vw" alt="{esc(slide["alt"])}" width="2256" height="1410" aria-hidden="{str(i!=0).lower()}" fetchpriority="{priority}">''')
        notes.append(f'''<div class="plate-note"{off}><span><span class="plate-index">{i+1:02} / {len(gallery):02} &nbsp; · &nbsp; </span>{esc(slide["label"])} <a class="art-note" href="gallery.html#{esc(slide['slug'])}" aria-label="Image notes for {esc(slide['title'])}">Image notes</a></span><a href="{esc(slide["url"])}">{esc(slide["title"])}<svg width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><path d="M4 16L16 4M5 4h11v11"/></svg></a></div>''')
    return f'''<section class="night" id="home" aria-label="Research illustrations" aria-roledescription="carousel">
      <div class="skyscape">{''.join(plates)}</div>
      <div class="frame vista">
        <div class="identity">
          <p class="overline">{esc(person['field'])}</p>
          <h1>{esc(person["name"])}</h1>
          <p class="vita">{biography}</p>
          <p class="leadership"><a href="coin.html">Founder of COIN</a><span aria-hidden="true"> · </span><a href="leadership.html">Chair of the ISI Astrostatistics SIG</a></p>
          <nav class="start" aria-label="Explore">
            <a class="programme-cta" href="programme.html">Research Programme</a>
            <a class="cvlink" href="cv.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.55" aria-hidden="true"><path d="M6 2.5h8L19 8v13.5H6zM13.5 3v5H19M9 12h7m-7 4h7"/></svg>Curriculum vitae</a>
          </nav>
        </div>
        <div class="plate-strip">
          <div class="plate-caption" aria-live="off" aria-atomic="true">{''.join(notes)}</div>
          <div class="plate-controls" hidden>
            <button type="button" data-move="-1" aria-label="Previous illustration"><svg viewBox="0 0 24 24"><path d="M20 12H4m7-7-7 7 7 7"/></svg></button>
            <button type="button" data-rotation aria-label="Pause gallery"><svg class="pause-mark" viewBox="0 0 24 24"><path d="M8.5 5v14m7-14v14" stroke-width="2.8"/></svg><svg class="play-mark" viewBox="0 0 24 24"><path d="M6.5 4 19 12 6.5 20Z" fill="currentColor" stroke="none"/></svg></button>
            <button type="button" data-move="1" aria-label="Next illustration"><svg viewBox="0 0 24 24"><path d="M4 12h16m-7-7 7 7-7 7"/></svg></button>
          </div>
        </div>
      </div>
    </section>
    <div class="frame editorial">
    {ribbon()}
    <section id="programme"><header class="spread-head"><h2>Research Programme</h2>
      <nav class="research-shortcuts" aria-label="Research shortcuts"><a class="readmore" href="#explorers">Interactive figures</a><a class="readmore" href="programme.html#directory">Explore all {sum(len(g['sections']) for g in programme["groups"])} themes</a></nav></header>
      <p class="personal-line">{esc(data['statement'])}</p>
      <div class="discipline-nav">{programme_links}</div>
    </section>
    <section class="feature-paper" id="sagui">
      <div><p class="kicker">{esc(study['label'])}</p><h2>{esc(study['title'])}</h2>
      <p>{esc(study['body'])}</p>{links(study['links'],classes='actions')}</div>
      <figure class="galaxy">
      <a href="{fig['src']}" aria-label="Enlarge the SAGUI segmentation maps">
        <img{attrs(src=fig['src'],alt=fig['alt'],width=fig['width'],height=fig['height'])} loading="lazy">
      </a>
      <figcaption>{esc(fig['caption'])} <a href="https://github.com/RafaelSdeSouza/sagui/blob/main/man/figures/sagui_segmentation_mosaic.png">Source</a></figcaption>
      </figure>
    </section>
    <section class="work"><header class="spread-head"><h2><a href="publications.html">Recent work</a></h2><a class="readmore" href="publications.html">All {publication_count} scholarly works</a></header>
    <div class="triptych">{highlights}</div>
    </section>
    <section id="explorers"><header class="spread-head"><h2>Interactive figures</h2><a class="readmore" href="software.html">Software &amp; tutorials</a></header>
    <nav class="lab-atlas" aria-label="Interactive figures and tutorials">{explorer_index()}</nav>
    <nav class="hands-on" aria-label="Other ways to explore"><a href="methods.html#counts">Count distributions</a><a href="line-profiles.html">Synthetic lines</a><a href="amada/">Open AMADA</a><a href="research.html#elsewhere">Forest ecology</a></nav></section>
    <section class="fr-lead"><div><p class="kicker">Research leadership</p><h2>From galaxy clusters to exoplanets</h2></div>
    <div><p>At our first COIN residency we began developing CosmoABC to infer cosmological parameters from counts of galaxy clusters. Years later, other astronomers used the same code to infer how often stars host planets.</p>
    <nav class="actions"><a href="impact.html#cosmoabc">Kepler and TESS studies</a><a href="leadership.html">Funding and leadership</a><a href="talks.html">Talks and slides</a></nav></div></section>
    <div class="closing-duo"><section id="bayesian-models"><a href="{book['url']}"><img width="494" height="648" loading="lazy" src="{book['cover']}" alt="{esc(book['cover_alt'])}"></a><div><p class="kicker">PROSE Award · 2018</p><h2><a href="{book['url']}">{esc(book['title'])}</a></h2><p>{esc(book['authors'])}</p><p>Cambridge University Press, 2017</p><nav class="actions"><a href="impact.html#book">Course syllabi</a></nav></div></section>
    <section><a href="coin.html"><img src="assets/images/coin-2024.png" loading="lazy" alt="COIN"></a><div><p class="kicker">Collaboration</p><h2><a href="coin.html">Cosmostatistics Initiative</a></h2><p>{esc(data['coin']['body'])}</p><nav class="actions"><a href="people.html">People &amp; Teaching</a><a href="coin.html">COIN residences</a></nav></div></section></div>
    <section class="story-window" id="writing" aria-labelledby="fiction-title">
      <img class="story-art" src="{esc(art['src'])}" alt="{esc(art['alt'])}" loading="lazy">
      <div class="story-words"><p class="kicker"><a href="writing.html">Science fiction &amp; essays</a></p>
      <blockquote>{esc(work['excerpt']).replace(chr(10), '<br>')}</blockquote>
      <h2 id="fiction-title"><a href="{esc(work['url'])}">{esc(work['title'])}</a></h2>
      <p>{esc(' and '.join(work['authors']))}</p>
      <nav class="actions"><a href="writing.html">Explore my writing</a></nav></div>
      <a class="story-book" href="{esc(work['url'])}"><img src="{esc(work['cover'])}" alt="{esc(work['cover_alt'])}" loading="lazy"></a>
    </section>
    <aside class="rio" id="rio"><a href="about.html#rio" class="skyline"><img src="assets/images/marks/rio.svg" width="560" height="175" loading="lazy" alt="Sugarloaf Mountain and the cable car above Guanabara Bay"><span>Pão de Açúcar · Rio de Janeiro</span></a>
    <div><p class="kicker">Rio de Janeiro, Brasil</p><h2>My first sky</h2><p>I’m from Rio de Janeiro, where I studied astronomy before moving to São Paulo for my PhD. That little cable car on its way up Pão de Açúcar is what we call the bondinho.</p><nav class="actions"><a href="about.html">More about me</a><a href="writing.html">My fiction and essays</a></nav></div></aside>
    <p class="credit" id="credits"><a href="gallery.html">Research gallery</a> · Seven Blender illustrations based on data, figures and results from my work.  <a href="people.html#wavelengths">Hubble and Webb observations</a></p></div>'''


def publication_status(record):
    if "accepted for publication" in record["bibtex"].lower():
        return "Accepted · arXiv preprint"
    return "arXiv preprint" if "preprint" in record["facets"] else ""

def programme_feature(programme, lookup):
    feature = programme["feature"]
    reference = lookup[feature["reference"]]
    controls, views, contours = [], [], []
    for i,mode in enumerate(feature["modes"]):
        k = mode["key"]
        hidden = " hidden" if i else ""
        controls.append(f'<button type="button" aria-pressed="{str(not i).lower()}" data-radius="{k}">{esc(mode["label"])}</button>')
        contours.append(f'<img src="assets/programme/gds4608-{k}.svg" alt="" width="267" height="267" data-coordinate="{k}"{hidden}>')
        views.append(f'''<div data-coordinate="{k}"{hidden}>
            <p>{esc(mode['caption'])}</p>
            <figure class="profile-pair">
              <figcaption><span>Median F277W intensity / peak</span><span class="keys"><b>● A</b><b>◆ B</b></span></figcaption>
              <img width="380" height="136" src="assets/programme/gds4608-plot-{k}.svg" alt="Profiles of the two centres in 30 radial bins. Vertical axis on a log scale from 0.0001 to 1.">
              <span class="radial-axis">{esc(mode['axis'])} ρ<sub>{k}</sub></span>
            </figure>
        </div>''')
    return f'''<section class="rp-sky" id="gds4608" aria-labelledby="rp-title">
      <header class="rp-intro">
        <h1 id="rp-title">Research <em>Programme</em></h1>
        <p>{esc(programme['intro'])}</p>
        <nav class="sky-nav"><a href="methods.html">Mathematical methods</a><a href="#directory">All 16 themes <span aria-hidden="true">↓</span></a><a href="research.html">Research archive</a></nav>
      </header>
      <div class="rp-feature">
        <p class="rp-label">RadialPaths <span>·</span> {reference['year']} <span>·</span> {publication_status(reference)}</p>
        <h2>{esc(programme['headline'])}</h2>
        <p>{esc(feature["lead"])}</p>
        <div class="radius-switch" role="group" aria-label="Radial coordinate" hidden>{''.join(controls)}</div>
      </div>
      <figure class="sky-field">
        <div class="sky-grid">
          <img src="assets/programme/gds4608-f277w.png" width="267" height="267" fetchpriority="high" alt="JADES GDS 4608 in F277W. Centre A lies at lower right, centre B near the middle. The contours trace equal values of the selected radial coordinate.">
          {''.join(contours)}
          <svg viewBox="0 0 267 267" aria-hidden="true" class="locators">
            <g fill="none" stroke-width=".72">
              <path stroke="#73e5e9" d="M221.5 183V161L234 148H245"/><circle stroke="#73e5e9" cx="221.5" cy="194.5" r="10"/>
              <path stroke="#ffb071" d="M125 128L92 95H78"/><path stroke="#ffb071" d="M133.5 126.5l11 11-11 11-11-11Z"/>
              <path stroke="#fffaf1" d="M14 243v4m0-2h33.33m0-2v4"/>
            </g>
            <g font-size="8" font-family="Arial, sans-serif" font-weight="600" stroke="#090f15" stroke-width="1.9" paint-order="stroke">
              <text x="239" y="144" fill="#8af5fc">A</text><text x="78" y="91" fill="#ffbd86">B</text>
              <text x="27" y="240" fill="#fffaf1" font-size="7">1″</text>
            </g>
          </svg>
          <div class="field-id"><strong>GDS 4608</strong>JWST / NIRCam · F277W</div>
          <button type="button" class="contour-toggle" aria-pressed="true" hidden>Contours</button>
        </div>
        <figcaption>JADES DR2 · GZMERGER29 · F277W in false colour. <span data-note>Contours mark steps of 0.1 in radius, with 0.5 in bold.</span></figcaption>
      </figure>
      <div class="rp-result">
        <div aria-live="polite" aria-atomic="true">{''.join(views)}</div>
        <nav class="sky-nav"><a data-pixel-link href="radialpaths.html?field=gzmerger29&amp;rho=D">Explore the pixels <span aria-hidden="true">↗</span></a>
        <a href="https://arxiv.org/html/2608.26326v1#S5.F5">Preprint · Fig. 5</a></nav>
      </div>
    </section>'''


def programme_rates(data):
    """Plot only the published temperature grid in the BBN interval."""
    marks, rows = [], []
    for temp, rate, factor in data["rows"]:
        x = 39 + (temp - .10) * 432
        y = 225 - rate * .5
        marks.append(f'<circle cx="{x:.2f}" cy="{y:.3f}" r="3.4" data-temp="{temp:.2f}" data-rate="{rate}" data-factor="{factor}" class="{"chosen" if temp == .8 else ""}"/>')
        rows.append(f'<tr><td>{temp:.2f}</td><td>{rate}</td><td>{factor:.3f}</td></tr>')
    horizontal = ''.join(f'<path d="M39 {225-v*.5}H428"/><text x="31" y="{230-v*.5}" text-anchor="end">{v}</text>' for v in range(0,401,100))
    vertical = ''.join(f'<path d="M{39+i*43.2:.2f} 25v200"/><text x="{39+i*43.2:.2f}" y="246" text-anchor="middle">{(i+1)/10:.1f}</text>' for i in range(10))
    return f'''<figure class="evidence rates">
      <svg viewBox="0 0 450 285" role="img" aria-label="Median deuterium capture rate increases from 5.755 to 364 cubic centimetres per mole per second between 0.1 and 1 GK. Exact values in the table below.">
      <text x="39" y="14">D(p,γ)³He  ·  Median rate (cm³ mol⁻¹ s⁻¹)</text>
      <g class="rates-grid">{horizontal}{vertical}</g>
      <text text-anchor="middle" x="233" y="272">Temperature (GK)</text>
      <path class="rates-guide" d="M0 25V225" transform="translate(341.4 0)"/>
      <g class="rates-dots">{''.join(marks)}</g></svg>
      <div class="rates-controls" hidden>
        <label for="temperature">Temperature</label>
        <input type="range" id="temperature" min="0" max="{len(rows)-1}" value="17" step="1" aria-valuetext="0.80 GK">
        <output for="temperature">0.80 GK</output>
      </div>
      <p class="rates-reading">Median rate <strong>264.2</strong> cm³ mol⁻¹ s⁻¹ · 68% factor <strong>1.022</strong></p>
      <figcaption><div><a class="source-tag" href="{esc(data['from'])}">{esc(data['source'])}</a><a href="{esc(data['doi'])}">Paper ↗</a></div>
      Replotted from our two-parameter fit over the temperature range relevant to primordial nucleosynthesis. Each point is a tabulated median. The uncertainty factor comes from the 16th and 84th percentiles.</figcaption>
      <details><summary>View the 20 tabulated rates</summary><table><thead><tr>{''.join(f"<th>{esc(h)}</th>" for h in data["columns"])}</tr></thead>
      <tbody>{''.join(rows)}</tbody></table></details>
    </figure>'''



def programme_image(plate, topic, lookup):
    paper = lookup[topic["examples"][plate["reference"]]]
    status = publication_status(paper)
    reference = esc(plate["source"]) + (" · " + status if status else "")
    extra = f'<a href="{esc(plate["explore"])}">Interactive figure ↗</a>' if plate.get("explore") else ''
    return f'''<figure class="evidence">
       <a class="plate-link" href="{esc(plate["src"])}" aria-label="Enlarge {reference}">
       <img src="{esc(plate["src"])}" loading="lazy" decoding="async" width="{plate['width']}" height="{plate['height']}" alt="{esc(plate['alt'])}"><span aria-hidden="true">Enlarge ↗</span></a>
       <figcaption><div><a class="source-tag" href="{esc(paper['links'][0]['url'])}">{reference}</a>{extra}</div>{esc(plate["caption"])}</figcaption>
    </figure>'''


def render_programme(programme, papers):
    lookup = {item['id']:item for item in papers}
    menu, sections = [], []
    for g, group in enumerate(programme['groups'],1):
        choices = ''.join(f'<li><a href="#{v["id"]}"><img src="assets/images/marks/{v["id"]}.svg" alt="" width="30" height="30">{esc(v["theme"])}</a></li>' for v in group['sections'])
        menu.append(f'<div><h2><a href="#{group["slug"]}"><small>0{g}</small>{esc(group["title"])}</a></h2><ul>{choices}</ul></div>')
        sections.append(f'<div class="group-head" id="{group["slug"]}"><h2><small>0{g}</small>{esc(group["title"])}</h2><a href="#directory">All themes ↑</a></div>')
        for topic in group['sections']:
            selected = []
            for key in topic['examples']:
                p = lookup[key]
                title = esc(p['title'])
                href = p['links'][0]['url'] if p['links'] else 'publications.html?topic='+topic['id']
                status = publication_status(p)
                if status: title += f' <span class="preprint-label">{status}</span>'
                selected.append(f'<li><time>{p["year"]}</time><a href="{esc(href)}">{title}</a></li>')
            figures = ''.join(programme_image(f,topic,lookup) for f in topic.get('figures',[]))
            if "table" in topic:
                figures = programme_rates(topic["table"])
            tid = topic["id"]
            shortcuts = links(topic["links"], classes="actions rp-links")
            if tid == "galaxies":
                shortcuts = "".join(links(topic["links"][a:b],classes="actions rp-links",aria_label=name)
                    for a,b,name in [(0,3,"SAGUI"),(3,6,"CAPIVARA"),(6,10,"RadialPaths")])
            related = f'<a class="all-records" href="publications.html?topic={tid}">All related publications ({len(topic["records"])}) →</a>'
            works = f'<ul>{"".join(selected)}</ul>{related}'
            aside = f'<aside class="rp-sources"><h4>Selected papers</h4>{works}</aside>'
            if figures:
                aside = f'<aside class="rp-plates">{figures}</aside>'
                works = f'<details class="rp-sources"><summary>{"Paper and related work" if len(selected)==1 else f"Selected papers ({len(selected)})"}</summary>{works}</details>'
            else:
                works = ''
            text = f'''<div class="rp-prose">
              <p class="kicker"><img width="44" height="44" src="assets/images/marks/{tid}.svg" alt="">{esc(topic['theme'])}</p>
              <h3>{esc(topic['title'])}</h3>{paragraphs(topic['paragraphs'])}
{shortcuts}{works}
            </div>'''
            sections.append(f'<article class="topic{" illustrated" if figures else ""}" id="{tid}">{text}{aside}</article>')
            if tid == 'galaxies':
                sections.append(programme_synthetic())
    return f'''{programme_feature(programme,lookup)}
    <div class="rp-contents" id="directory"><header><h2>Research themes</h2>
    <nav><a href="contributions.html">Selected work</a><a href="publications.html">All {len(papers)} publications →</a></nav></header>
    <nav class="theme-list" aria-label="Research themes">{''.join(menu)}</nav></div>
    <div class="programme">{''.join(sections)}</div>
    <nav class="actions"><a href="research.html">Research archive</a><a href="people.html">People &amp; Teaching</a><a href="contact.html">Contact</a><a href="#directory">All themes</a></nav>
    <dialog id="paper-viewer" aria-label="Enlarged research figure"><form method="dialog"><a target="_blank" rel="noopener">Original image ↗</a><button>Close ×</button></form><div></div></dialog>'''


def programme_synthetic():
    return f'''<div class="rp-synthetic">
    <div><p class="kicker">RadialPaths · Teaching example</p><h3>Adding a second centre</h3><p>With one centre, both peaks contribute to a single radial profile. Give the second peak a centre of its own and follow the contours between them. The outline stays the same, yet each peak now has its own profile.</p><a href="#gds4608">Return to the Webb observation ↑</a></div>
    <figure class="depth" id="depth">
      <div class="relief">
        <img src="assets/images/observatory/radial-depth-2.webp" alt="Two peaks on a single irregular footprint. Blue and copper regions indicate which centre is closer." width="1680" height="1120" data-shape="2">
        <img src="assets/images/observatory/radial-depth-1.webp" alt="The same footprint with one centre. The second peak disappears and the contours extend across the entire footprint." width="1680" height="1120" data-shape="1" aria-hidden="true">
      </div>
      <div class="depth-controls" role="group" aria-label="RadialPaths reference centres" hidden>
        <button type="button" data-centres="1" aria-pressed="false">One centre</button>
        <button type="button" data-centres="2" aria-pressed="true">Two centres</button>
      </div>
      <figcaption><a href="research.html#radialpaths">RadialPaths</a> · arXiv preprint · Synthetic example. <span aria-live="polite">Colour marks the nearer centre. Height shows how far inward a point lies between the boundary and that centre.</span></figcaption>
    </figure></div>'''


def render_teaching_example(pair):
    photo_credit = f'<a href="{esc(pair["source"])}">{esc(pair["object"])}</a> · {esc(pair["credit"])}'
    return f'''<section class="light-lesson" id="wavelengths">
      <p class="kicker">Classroom exercise</p>
      <h2>Dust lanes in visible and infrared light</h2>
      <p>Follow a dark lane along one of the spiral arms of NGC 628. As you slide from the Hubble image to the Webb image, look for the infrared glow of the very dust that obscures the stars in visible light.</p>
      <button type="button" hidden data-compare aria-haspopup="dialog">Compare Hubble and Webb</button>
      <p class="lesson-credit">Images from the PHANGS team · <a href="{esc(pair['source'])}">NASA Scientific Visualization Studio</a></p>
    </section>
    <dialog id="compare" aria-labelledby="compare-heading">
      <div class="lightbox-top"><h2 id="compare-heading">NGC 628 <em>in two lights</em></h2><button type="button" data-close aria-label="Close comparison" autofocus>×</button></div>
      <div class="reveal">
        <img src="{pair['webb']}" alt="Orange filaments of dust define the arms of NGC 628 in the infrared Webb image." width="2304" height="1443">
        <img src="{pair['hubble']}" alt="Young blue stars stand out along the same arms in the Hubble view." width="2304" height="1443">
        <span class="scope-left">Hubble</span><span class="scope-right">Webb</span><i aria-hidden="true"></i>
        <input type="range" value="50" min="0" max="100" aria-label="Amount of the Hubble image visible" aria-describedby="comparison-help">
      </div>
      <p id="comparison-help">Drag the divider or use the arrow keys. Follow a dark dust lane in the Hubble image to see where it glows in Webb’s infrared view.</p>
      <p class="scope-credit">{photo_credit}</p>
    </dialog>
'''


def render_people_features(data):
    feature, exercise=data['feature'],data['exercise']
    return f'''<header class="new-head"><h1>People &amp; Teaching</h1><p>{esc(data['summary'])}</p>
    <nav class="actions"><a href="#mentorship">Research students</a><a href="#teaching">Courses</a><a href="#wavelengths">Image comparison</a><a href="programme.html">Research Programme</a></nav></header>
    <div class="twins"><section><p class="kicker">Student-led research</p><h2>{esc(feature['title'])}</h2><p>{esc(feature['body'])}</p>{links(feature['links'],classes='actions')}</section>
    <section><p class="kicker">Classroom exercise</p><h2>{esc(exercise['title'])}</h2><p>{esc(exercise['body'])}</p>{links(exercise['links'],classes='actions')}</section></div>'''


def render_contact(profile):
    return f'''<header class="new-head"><h1>Contact</h1><p class="lead-question"><a href="mailto:{esc(profile['email'])}">{esc(profile['email'])}</a></p>
    <nav class="actions"><a href="cv.html">Academic CV</a><a href="{esc(profile['links']['github'])}">GitHub</a><a href="{esc(profile['links']['linkedin'])}">LinkedIn</a><a href="coin.html">COIN</a><a href="about.html">Biography</a></nav></header>
    <section class="triptych">''' + ''.join(f'<a href="{esc(item["url"])}"><span class="kicker">{esc(item["role"])}</span><h2>{esc(item["institution"])}</h2></a>' for item in profile['affiliations']) + '</section>'


def branch_map(data):
    return '<section class="lineages"><h2>Research collaborations</h2><p class="kicker">Cosmostatistics Initiative</p><div>'+''.join(
        f'<article><p class="kicker">{esc(rec["field"])}</p><h3>{esc(rec["title"])}</h3><p>{esc(rec["result"])}</p>{links(rec["links"],classes="actions")}</article>' for rec in data['branches']
    )+'</div>'+ links(data['project_links'],classes="actions")+'</section>'


def archive_index(programme):
    items = ''.join(f'<option value="{t["id"]}">{esc(t["theme"])}</option>' for group in programme["groups"] for t in group["sections"])
    return f'<div class="by-topic" hidden><label for="topic-filter">Research theme</label><select id="topic-filter"><option value="">All themes</option>{items}</select><button type="button" id="reset-filters">Clear filters</button></div>'


RESEARCH_LAYOUTS = {
    "scientific-plate": {
        "spread": "primary-spread",
        "figure_class": "slot",
        "figure_style": "--col:3;--span:9;--tcol:2;--tspan:7;--mcol:1;--mspan:4",
        "role": "primary",
        "copy_style": "--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4",
    },
    "object-left": {
        "spread": "secondary-spread",
        "figure_class": "slot",
        "figure_style": "--col:3;--span:5;--tcol:2;--tspan:4;--mcol:1;--mspan:4",
        "role": "secondary",
        "copy_style": "--col:9;--span:4;--tcol:6;--tspan:3;--mcol:1;--mspan:4",
    },
    "figure-inline": {
        "spread": "text-spread",
        "figure_class": "slot historical-figure",
        "figure_style": None,
        "role": "secondary",
        "copy_style": "--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4",
    },
    "documentary": {
        "spread": "documentary-spread",
        "figure_class": "slot",
        "figure_style": "--col:3;--span:2;--tcol:2;--tspan:2;--mcol:1;--mspan:4",
        "role": "documentary",
        "copy_style": "--col:6;--span:6;--tcol:6;--tspan:3;--mcol:1;--mspan:4",
    },
    "quiet": {
        "spread": "text-spread", "figure_class": "", "figure_style": None,
        "role": "", "copy_style": "--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4",
    },
    "compact": {
        "spread": "text-spread", "figure_class": "", "figure_style": None,
        "role": "", "copy_style": "--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4",
    },
}


def research_figure(figure: dict, config: dict) -> str:
    caption = esc(figure.get("caption", "")).replace(chr(10), "<br>")
    if figure.get("caption_link"):
        link = figure["caption_link"]
        caption += f' <a href="{esc(link["url"])}">{esc(link["label"])}</a>'
    image = f'<img{attrs(src=figure["src"], alt=figure["alt"], width=figure.get("width"), height=figure.get("height"), loading="lazy")}>'
    if figure.get("href"):
        link_class = "scientific" if config["role"] != "documentary" else None
        image = f'<a{attrs(class_=link_class, href=figure["href"], aria_label=figure.get("aria_label"))}>{image}</a>'
    style = f' style="{config["figure_style"]}"' if config["figure_style"] else ""
    return f'<figure class="{config["figure_class"]}"{style} data-role="{config["role"]}">{image}<figcaption class="caption">{caption}</figcaption></figure>'


def research_entry(item: dict) -> str:
    config = RESEARCH_LAYOUTS[item["layout"]]
    figure = research_figure(item["figure"], config) if item.get("figure") else ""
    rendered_body = []
    for paragraph in item["body"]:
        text = esc(paragraph)
        for phrase in item.get("emphasis", []):
            text = text.replace(esc(phrase), f"<em>{esc(phrase)}</em>")
        rendered_body.append(f"<p>{text}</p>")
    return f'''<article class="object-section grid scientific-object {config["spread"]}" id="{esc(item["id"])}">
<p class="slot metadata" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4">{esc(item.get("metadata", ""))}</p>
<header class="slot object-heading" style="--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4"><h2 class="major-title">{esc(item["title"])}</h2></header>
{figure}
<div class="slot scientific-prose object-copy" style="{config["copy_style"]}">{''.join(rendered_body)}{links(item.get("links", []), classes="link-line citation-links")}</div>
</article>'''


def render_research(data: dict) -> str:
    opening = paragraphs(data["opening"])
    entries = "\n".join(research_entry(item) for item in data["current_work"])
    trajectory = "\n".join(research_entry(item) for item in data["trajectory"])
    domains = "".join(f'<li><a href="{esc(item["url"])}">{esc(item["label"])}</a></li>' for item in data["domains"])
    return f'''<span class="anchor-compat" id="research-interest-grid"></span><span class="anchor-compat" id="research-application-grid"></span><span class="anchor-compat" id="research-video-grid"></span><span class="anchor-compat" id="videos"></span>
<header class="page-opening grid"><h1 class="slot label" style="--col:1;--span:2;--tcol:1;--tspan:2;--mcol:1;--mspan:4">Research archive</h1><div class="slot reflection" style="--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4">{opening}</div></header>
<nav class="actions jump"><a href="programme.html">Research Programme</a><a href="contributions.html">Selected work</a><a href="methods.html">Mathematical methods</a><a href="#domains">Browse by subject</a><a href="#elsewhere">Ecology</a></nav>
<span id="current-work"></span>
{entries}
<div class="sequence-marker" aria-label="Recent to early"><span>Recent</span><i aria-hidden="true"></i><span>Early</span></div>
{trajectory}
<section class="open-strip" id="elsewhere"><p class="kicker">Ecology</p><div><h2>Forest expansion in Italy since the 1930s</h2><p>{esc(data["elsewhere"]["body"])}</p><a href="{data['elsewhere']['url']}">{esc(data["elsewhere"]["citation"])}</a></div></section>
<span id="domains"></span><section class="object-section grid research-terminal-index"><h2 class="slot label" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4">Across astronomy</h2><div class="slot" style="--col:3;--span:9;--tcol:2;--tspan:7;--mcol:1;--mspan:4"><ol class="domain-sequence" aria-label="Physical scales and observational settings">{domains}</ol>{links(data["end_links"], classes="link-line citation-links")}</div></section>'''


def appointment_rows(records: list[dict]) -> str:
    return "\n".join(
        f'<article class="archive-record grid appointment" data-appointment-type="{esc(item["appointment_type"])}"><p class="year slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1">{esc(year_range(item))}</p><h3 class="record-name slot" style="--col:3;--span:4;--tcol:2;--tspan:3;--mcol:2;--mspan:3"><a href="{esc(item["url"])}">{esc(item["institution"])}</a></h3><div class="record-detail slot" style="--col:7;--span:4;--tcol:5;--tspan:3;--mcol:2;--mspan:3"><p>{esc(item["role"])}</p></div><p class="country slot" style="--col:11;--span:2;--tcol:8;--tspan:1;--mcol:2;--mspan:3">{esc(item["country"])}</p></article>'
        for item in records
    )


def render_about(data: dict, writing: dict) -> str:
    opening = data["opening"]
    current = []
    for item in data["current"]:
        name = esc(item["name"])
        if item.get("url"):
            name = f'<a href="{esc(item["url"])}">{name}</a>'
        current.append(f'''<article class="current-record grid">
<p class="year slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1">{esc(item["years"])}</p>
<h3 class="record-name slot" style="--col:3;--span:4;--tcol:2;--tspan:3;--mcol:2;--mspan:3">{name}</h3>
<p class="record-detail slot" style="--col:7;--span:3;--tcol:5;--tspan:2;--mcol:2;--mspan:3">{esc(item["role"])}</p>
<p class="country slot" style="--col:10;--span:3;--tcol:7;--tspan:2;--mcol:2;--mspan:3">{esc(item["detail"])}</p>
</article>''')
    education = "".join(
        f'<article class="archive-record grid education-record"><p class="year slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1">{esc(item["years"])}</p><h3 class="record-name slot" style="--col:3;--span:4;--tcol:2;--tspan:3;--mcol:2;--mspan:3">{esc(item["institution"])}</h3><div class="record-detail slot" style="--col:7;--span:4;--tcol:5;--tspan:3;--mcol:2;--mspan:3"><p>{esc(item["degree"])}</p><p class="thesis"><em>{esc(item["thesis"])}</em></p></div></article>'
        for item in data["education"]
    )
    recognition = []
    for item in data["recognition"]:
        if item["kind"] == "book-award":
            recognition.append(f'''<article class="recognition-book grid"><p class="year slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1">{esc(item["year"])}</p><figure class="slot" style="--col:3;--span:2;--tcol:2;--tspan:2;--mcol:1;--mspan:2" data-role="documentary"><a href="{esc(item["title_url"])}"><img{attrs(src=item["cover"], alt=item["cover_alt"], width=item["cover_width"], height=item["cover_height"])}></a></figure><div class="slot recognition-book-copy" style="--col:5;--span:6;--tcol:4;--tspan:5;--mcol:3;--mspan:2"><h3 class="ordinary-title"><a href="{esc(item["title_url"])}"><em>{esc(item["title"])}</em></a></h3><p class="book-authors caption">{esc(item["authors"])}</p><p class="caption book-publisher">{esc(item["publisher"])}</p><p class="award-name"><a href="{esc(item["url"])}">{esc(item["name"])}</a><span class="caption">{esc(item["category"])}</span></p></div></article>''')
        else:
            name = esc(item["name"])
            if item.get("url"):
                name = f'<a href="{esc(item["url"])}">{name}</a>'
            recognition.append(f'<article class="archive-record grid recognition-record"><p class="year slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1">{esc(item["year"])}</p><h3 class="record-name slot" style="--col:3;--span:4;--tcol:2;--tspan:3;--mcol:2;--mspan:3">{name}</h3><div class="record-detail slot" style="--col:7;--span:4;--tcol:5;--tspan:3;--mcol:2;--mspan:3"><p>{esc(item["detail"])}</p></div></article>')
    created = data["created"]
    leadership = []
    for item in data["leadership"]:
        name = esc(item["name"])
        if item.get("url"):
            name = f'<a href="{esc(item["url"])}">{name}</a>'
        years = f'<p class="year">{esc(item["years"])}</p>' if item.get("years") else ""
        leadership.append(f'<article class="service-record">{years}<h3>{name}</h3><p class="role">{esc(item["role"])}</p></article>')
    biography = "".join(f"<p>{esc(paragraph)}</p>" for paragraph in opening["biography"])
    return f'''<section class="opening grid bio-opening" aria-labelledby="about-title">
<h1 class="label slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4" id="about-title">Bio</h1>
<h2 class="slot bio-name" style="--col:3;--span:5;--tcol:2;--tspan:4;--mcol:1;--mspan:4">{esc(opening["name"])}</h2>
<figure class="slot image-portrait bio-portrait" style="--col:9;--span:4;--tcol:6;--tspan:3;--mcol:1;--mspan:4" data-role="portrait"><img{attrs(src=opening["portrait"], alt=opening["portrait_alt"], width=opening["portrait_width"], height=opening["portrait_height"])}><figcaption id="rio"><img src="assets/images/marks/rio.svg" width="560" height="175" alt="" loading="lazy">Pão de Açúcar (Sugarloaf Mountain) · Rio de Janeiro</figcaption></figure>
<div class="slot bio-narrative" style="--col:3;--span:5;--tcol:2;--tspan:4;--mcol:1;--mspan:4">{biography}</div>
{links(opening["links"], classes="slot link-line bio-opening-links", aria_label="Biography links")}
</section>
{ribbon()}
<section class="archive-section bio-current" aria-labelledby="current-title"><h2 class="label section-label" id="current-title">Current</h2><div class="archive-list">{''.join(current)}</div></section>
<section class="archive-section compact-appointments" id="career" aria-labelledby="trajectory-title"><h2 class="label section-label" id="trajectory-title">Trajectory · 2010—present</h2><div class="archive-list">{appointment_rows(data["appointments"])}</div></section>
<section class="archive-section bio-recognition" aria-labelledby="recognition-title"><h2 class="label section-label" id="recognition-title">Recognition</h2><div class="archive-list">{''.join(recognition)}</div></section>
<section class="archive-section bio-community grid" aria-labelledby="service-title">
<h2 class="label slot" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4" id="service-title">Scientific community</h2>
<figure class="slot compact-coin-mark" style="--col:3;--span:2;--tcol:2;--tspan:2;--mcol:1;--mspan:2" data-role="documentary"><img{attrs(src=created["mark"], alt=created["mark_alt"], width=created["mark_width"], height=created["mark_height"])}></figure>
<div class="slot created-record" style="--col:5;--span:4;--tcol:4;--tspan:3;--mcol:3;--mspan:2"><p class="year">{esc(created["year"])}</p><h3 class="ordinary-title" id="created-title">{esc(created["name"])}</h3><p class="metadata">{esc(created["role"])}</p><p class="community-copy">{esc(created["body"])}</p><p class="link-line"><a href="{esc(created["url"])}">{esc(created["link_label"])}</a></p></div>
<div class="slot compact-service" style="--col:9;--span:4;--tcol:7;--tspan:2;--mcol:1;--mspan:4"><p class="label leadership-label">Scientific leadership</p>{''.join(leadership)}</div>
</section>
<section class="archive-section compact-education" aria-labelledby="education-title"><h2 class="label section-label" id="education-title">Education</h2><div class="archive-list">{education}</div></section>
<section class="archive-section grid bio-end" aria-label="Short biography and curriculum vitae">
<div class="slot short-bio" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4"><h2 class="label">Short bio</h2></div>
<div class="slot short-bio-copy" style="--col:3;--span:6;--tcol:2;--tspan:4;--mcol:1;--mspan:4"><p>{esc(data["short_bio"])}</p></div>
<div class="slot full-cv" style="--col:10;--span:3;--tcol:6;--tspan:3;--mcol:1;--mspan:4"><h2 class="label">Full curriculum vitae</h2><p><a href="cv.html">Read or download the full CV</a></p></div>
{links(data["selected_links"], classes="slot link-line bio-selected-links", aria_label="Selected professional links")}
</section>'''


def mentoring_rows(data: dict) -> tuple[str, int]:
    groups = []
    total = 0
    for group in data["groups"]:
        rows = []
        for person in group["records"]:
            total += 1
            project = person.get("project")
            details = [person["degree"]] if project else []
            if project and person.get("institution"):
                details.append(person["institution"])
            if person.get("outcome"):
                details.append(person["outcome"])
            if not project:details.append(person['degree'])
            detail_markup = "".join(f"<p>{esc(item)}</p>" for item in details)
            name = esc(person["name"])
            if person.get("url"):
                name = f'<a href="{esc(person["url"])}">{name}</a>'
            rows.append(f'<article class="mentor-row grid"><div class="slot marginal mentor-date" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4"><p>{esc(year_range(person))}</p><p>{esc(person["status"])}</p></div><h3 class="slot mentor-name" style="--col:3;--span:4;--tcol:2;--tspan:3;--mcol:1;--mspan:4">{name}</h3><p class="slot mentor-project" style="--col:7;--span:4;--tcol:5;--tspan:3;--mcol:1;--mspan:4">{esc(project or person.get("institution",""))}</p><div class="slot mentor-meta" style="--col:11;--span:2;--tcol:8;--tspan:1;--mcol:1;--mspan:4">{detail_markup}</div></article>')
        groups.append(f'<section class="mentor-group" aria-labelledby="people-{esc(group["id"])}"><h2 class="label people-section-label" id="people-{esc(group["id"])}">{esc(group["label"])}</h2>{"".join(rows)}</section>')
    return "".join(groups), total


def teaching_rows(data: dict) -> tuple[str, int]:
    rows = []
    for item in data["teaching"]:
        rows.append(f'<article class="catalogue-row grid teaching-row"><div class="slot marginal" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1"><p>{esc(item["years"])}</p><p>{esc(item["term"])}</p></div><h3 class="slot record-name" style="--col:3;--span:5;--tcol:2;--tspan:4;--mcol:2;--mspan:3">{esc(item["course"])}</h3><div class="slot record-detail" style="--col:8;--span:3;--tcol:6;--tspan:2;--mcol:2;--mspan:3"><p>{esc(item["level"])}</p></div><p class="slot metadata" style="--col:11;--span:2;--tcol:8;--tspan:1;--mcol:2;--mspan:3">{esc(item["enrolment"])} students</p></article>')
    return "".join(rows), len(rows)


def student_path():
    return """<section class="fr-lead"><div><p class="kicker">Student-led research</p><h2>From masking to morphology</h2></div>
    <div><p>How do we compare galaxy shapes when foreground stars interfere? Yash Gondhalekar led the galmask paper on removing contaminating sources. He then led our study of jellyfish galaxy candidates in Fornax, Antlia and Hydra, using the software to prepare S-PLUS images for comparison.</p>
    <nav class="actions"><a href="https://doi.org/10.3847/2515-5172/ac780b">galmask</a><a href="https://doi.org/10.1093/mnras/stae1410">S-PLUS study</a><a href="impact.html#book">Teaching resources</a><a href="talks.html">Talks and slides</a></nav></div></section>"""


def render_people(data: dict) -> tuple[str, int, int]:
    mentoring, mentoring_count = mentoring_rows(data)
    teaching, teaching_count = teaching_rows(data)
    markup = render_people_features(data) + student_path() + f'<section id="mentorship" class="people-catalogue" data-people-catalogue>{mentoring}</section><h2 id="teaching" class="label people-section-label">Teaching</h2><p class="course-link"><a href="https://github.com/RafaelSdeSouza/astrostats-2025">Astrostatistics at IAG, University of São Paulo · 2025 course materials</a></p><section class="catalogue teaching-catalogue" data-teaching-catalogue>{teaching}</section>'
    markup += render_teaching_example(load("home.json")["observation"])
    return markup, mentoring_count, teaching_count


SOFTWARE_ACTIONS = (
    ("app_url", "Open app"),
    ("paper_url", "Paper"), ("docs_url", "Docs"),
    ("notebook_url", "Notebook"), ("arxiv_url","arXiv version"), ("github_url", "GitHub"),
    ("release_url", "Release"),
)


def software_rows(catalogue: dict) -> tuple[str, int]:
    indexed = []
    for group in ("published", "systems"):
        for project in catalogue[group]:
            indexed.append((len(indexed), project))
    indexed.sort(key=lambda pair: (-(int(pair[1]["year"]) if pair[1].get("year") else -1), pair[0]))
    rows = []
    for _, project in indexed:
        display = project.get("display_name") or project["name"]
        actions = [(project['tutorial_label'], project['getting_started_url'])]
        actions.extend((('arXiv preprint' if field=='paper_url' and 'arxiv.org' in project[field] else label), project[field])
                       for field, label in SOFTWARE_ACTIONS if project.get(field))
        if project['name'] in ('SAGUI','CAPIVARA'):
            actions.insert(0,('Explore regional data',project['name'].lower()+'.html'))
        if project['name'] in ('RadialPaths','spectropath'):
            label='Explore JADES' if project['name']=='RadialPaths' else 'Explore MaNGA'
            actions.insert(0,(label,project['name'].lower()+'.html'))
        if project['name']=='SCONCE-SCMS':
            actions.insert(0,('Explore the 3D cosmic web','sconce.html'))
        if project['name'] in ('SCONCE-SCMS','cosmoabc'):
            actions.append(('Independent applications', 'impact.html#'+('sconce' if project['name']=='SCONCE-SCMS' else 'cosmoabc')))
        if project.get("registry_url"):
            actions.append((project.get("registry_label") or "Registry", project["registry_url"]))
        primary = next((project.get(field) for field in ("app_url", "docs_url", "github_url", "paper_url", "release_url", "registry_url") if project.get(field)), None)
        heading = esc(display)
        if primary:
            heading = f'<a href="{esc(primary)}">{heading}</a>'
        mark = f'<img class="project-mark" loading="lazy" src="{esc(project["logo"])}" alt="{esc(display)} project mark">' if project.get("logo") else ""
        action_markup = "".join(f'<a href="{esc(url)}">{esc(label)}</a>' for label, url in actions)
        rows.append(f'<article class="catalogue-row grid software-row" id="{slugify(project["name"])}"><div class="slot marginal" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1"><p>{esc(project.get("year") or "—")}</p><p>{esc(project["status"])}</p></div><div class="slot project-identity" style="--col:3;--span:3;--tcol:2;--tspan:2;--mcol:2;--mspan:3"><h2 class="catalogue-title">{heading}</h2>{mark}</div><div class="slot project-purpose" style="--col:6;--span:4;--tcol:4;--tspan:3;--mcol:2;--mspan:3"><p>{esc(project["purpose"])}</p><p class="project-problem">{esc(project["problem"])}</p></div><nav class="slot link-line catalogue-actions" style="--col:10;--span:3;--tcol:7;--tspan:2;--mcol:2;--mspan:3">{action_markup}</nav></article>')
    return "\n".join(rows), len(rows)


def format_venue(record: dict) -> str:
    parts = []
    venue = record.get("venue") or record.get("publisher")
    if venue:
        parts.append(str(venue))
    if record.get("volume"):
        parts.append(f"vol. {record['volume']}")
    if record.get("number"):
        parts.append(f"no. {record['number']}")
    if record.get("pages"):
        parts.append(str(record["pages"]))
    elif record.get("eid"):
        parts.append(str(record["eid"]))
    return ", ".join(parts)


def publication_rows(records: list[dict]) -> str:
    topics = {}
    for group in load("programme.json")["groups"]:
        for item in group["sections"]:
            for key in item["records"]:
                topics.setdefault(key, []).append(item["id"])
    rows = []
    preferred = ("DOI", "ADS", "arXiv")
    for record in records:
        record_links = record.get("links") or []
        primary = next((link for label in preferred for link in record_links if link.get("label") == label), record_links[0] if record_links else None)
        title = esc(record["title"])
        if primary:
            title = f'<a href="{esc(primary["url"])}">{title}</a>'
        link_markup = "".join(f'<a href="{esc(link["url"])}">{esc(link["label"])}</a>' for link in record_links)
        facets = " ".join(str(item) for item in record.get("facets", []))
        search_parts = [record.get(key) for key in ("title", "authors", "year", "venue", "publisher", "volume", "number", "pages", "eid")] + [link.get("url") for link in record_links]
        search = " ".join(str(item) for item in search_parts if item).lower()
        names = record["authors"].split(" and ")
        def author(s):
            return '<strong>'+esc(s)+'</strong>' if re.match(r'^de souza, (r[. ]|rafael)',s,re.I) else esc(s)
        full_list = ' · '.join(author(n) for n in names)
        if len(names) > 5:
            author_block = (f'<details class="catalogue-authors"><summary>{author(names[0])} et al. '
                            f'<span>All {len(names)} authors</span></summary><p>{full_list}</p></details>')
        else:
            author_block = f'<p class="catalogue-authors">{full_list}</p>'
        status = publication_status(record) or record['type']
        displayed_bibtex = "\n".join(line.rstrip() for line in record["bibtex"].splitlines())
        rows.append(f'<article class="catalogue-row grid publication-row" data-id="{esc(record["id"])}" data-topics="{" ".join(topics.get(record["id"], []))}" data-facets="{esc(facets)}" data-first-author="{str(bool(record.get("firstAuthor"))).lower()}" data-search="{esc(search)}"><div class="slot marginal" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:1"><p>{esc(record["year"])}</p><p>{esc(status)}</p></div><div class="slot" style="--col:3;--span:7;--tcol:2;--tspan:5;--mcol:2;--mspan:3"><h2 class="catalogue-title">{title}</h2>{author_block}</div><div class="slot catalogue-meta" style="--col:10;--span:3;--tcol:7;--tspan:2;--mcol:2;--mspan:3"><p>{esc(format_venue(record))}</p><nav class="link-line">{link_markup}</nav><details><summary>BibTeX</summary><pre>{esc(displayed_bibtex)}</pre></details></div></article>')
    return "\n".join(rows)


def render_publication_summary(path: Path, publication_count: int, *, check: bool) -> None:
    text = path.read_text(encoding="utf-8")
    updated = re.sub(
        r'<p class="archive-count">\d+ scholarly works</p>',
        f'<p class="archive-count">{publication_count} scholarly works</p>',
        text,
        count=1,
    )
    updated = re.sub(
        r'(<p class="metadata" id="publication-count" data-publication-count aria-live="polite">)Showing \d+ of \d+ records(</p>)',
        rf'\1Showing {publication_count} of {publication_count} records\2',
        updated,
        count=1,
    )
    updated = re.sub(
        r'(<meta name="description" content="The complete scholarly publication record of Rafael S\. de Souza: )\d+( unique works\.\">)',
        rf'\g<1>{publication_count}\2',
        updated,
        count=1,
    )
    updated = re.sub(
        r'(<meta property="og:description" content="The complete scholarly publication record of Rafael S\. de Souza: )\d+( unique works\.\">)',
        rf'\g<1>{publication_count}\2',
        updated,
        count=1,
    )
    if check:
        if updated != text:
            raise SystemExit(f"{path.name}: publication summary is stale; run make update")
    elif updated != text:
        path.write_text(updated, encoding="utf-8")


def timepiece():
    """Parametric clock face. The next dial contracts and rotates inside the last."""
    ticks = ''.join(f'<path d="M0 -98v{10 if j%5==0 else 4}" stroke-width="{1.8 if j%5==0 else .8}" transform="rotate({j*6})"/>' for j in range(60))
    dial = f'<defs><g id="city-dial"><circle r="100"/>{ticks}<path d="M-48 -21L0 -74L37 -51" stroke="#b05125" stroke-width="2.3"/></g></defs>'
    dials = ''.join(f'<use href="#city-dial" transform="rotate({i*23}) scale({.78**i:.5f})"/>' for i in range(10))
    return '<svg viewBox="-106 -106 212 212" fill="none" stroke="currentColor" stroke-width=".7">' + dial + dials + '</svg>'


def writing_rows(data: dict) -> tuple[str, int]:
    rows = []
    works = [work for work in data["works"] if not work.get("featured")]
    for work in works:
        authors = work["authors"] if isinstance(work["authors"], str) else " and ".join(work["authors"])
        meta = " · ".join(str(item) for item in (work.get("type"), work.get("date") or work.get("year")) if item)
        essay = work.get("type") == "Essay"
        cover_style = "--col:10;--span:2;--tcol:7;--tspan:2;--mcol:1;--mspan:2" if essay else "--col:3;--span:2;--tcol:2;--tspan:2;--mcol:1;--mspan:2"
        cover = ""
        if work.get("cover"):
            alt = work.get("cover_alt") or f'Cover of {work["title"]}'
            cover = f'<figure class="slot writing-cover" style="{cover_style}"><a href="{esc(work["url"])}"><img loading="lazy" src="{esc(work["cover"])}" alt="{esc(alt)}"></a></figure>'
        if work['id'] == 'a-journey-into-the-void':
            cover = cover.replace('</figure>', '<figcaption>Cover text · <em>Beyond the Veil</em></figcaption></figure>')
        if work.get("cover"):
            copy_style = "--col:3;--span:6;--tcol:2;--tspan:5;--mcol:1;--mspan:4" if essay else "--col:6;--span:6;--tcol:4;--tspan:5;--mcol:1;--mspan:4"
        else:
            copy_style = "--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4"
        excerpt = f'<p>{esc(work["excerpt"]).replace(chr(10), "<br>")}</p>' if work.get("excerpt") else ""
        summary = f'<p>{esc(work["summary"])}</p>' if work.get("summary") else ""
        citation = f'<p class="citation">{esc(work["citation"])}</p>' if work.get("citation") else ""
        copy = f'<div class="slot writing-copy" style="{copy_style}"><h2><a href="{esc(work["url"])}">{esc(work["title"])}</a></h2><p class="writing-authors">{esc(authors)}</p>{excerpt}{summary}{citation}<nav class="link-line"><a href="{esc(work["url"])}">Read</a></nav></div>'
        classes = "writing-item writing-object" if cover else "writing-item writing-text"
        if essay:
            classes += " writing-essay"
        if work['id'] == 'the-city-of-endless-time':
            cover = '<div class="slot city-plate" aria-hidden="true" style="--col:10;--span:3;--tcol:6;--tspan:3;--mcol:1;--mspan:4">' + timepiece() + '</div>'
            copy = copy.replace('--tcol:2;--tspan:6;', '--tcol:2;--tspan:4;')
        objects = copy + cover if essay or work['id']=='the-city-of-endless-time' else cover + copy
        rows.append(f'<article class="{classes} grid" id="{work["id"]}"><p class="slot writing-meta" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4">{esc(meta)}</p>{objects}</article>')
    return "\n".join(rows), len(works)


def render_writing(data: dict) -> tuple[str, int]:
    featured = next(item for item in data["works"] if item.get("featured"))
    authors = featured["authors"] if isinstance(featured["authors"], str) else " and ".join(featured["authors"])
    archive, count = writing_rows(data)
    return f'''<header class="page-opening writing-feature grid"><h1 class="slot label" style="--col:1;--span:2;--tcol:1;--tspan:2;--mcol:1;--mspan:4">Writing</h1><div class="slot feature-text" style="--col:3;--span:6;--tcol:2;--tspan:5;--mcol:1;--mspan:4"><p class="kicker">Science fiction</p><blockquote class="literary-excerpt">{esc(featured["excerpt"]).replace(chr(10), '<br>')}</blockquote><p class="caption"><cite>{esc(featured["title"])}</cite><br>{esc(authors)}</p><nav class="link-line"><a href="{esc(featured["url"])}">Read on Wattpad</a></nav></div><figure class="slot feature-cover" style="--col:10;--span:2;--tcol:7;--tspan:2;--mcol:2;--mspan:2" data-role="documentary"><a href="{esc(featured["url"])}"><img src="{esc(featured["cover"])}" alt="{esc(featured["cover_alt"])}"></a></figure></header><section class="writing-catalogue" id="writing-grid" aria-labelledby="writing-archive-title"><h2 class="label" id="writing-archive-title">More fiction &amp; essays</h2><div data-writing-archive>{archive}</div></section>''', count


def render_coin(data: dict) -> str:
    opening = paragraphs(data["opening"])
    residences = "".join(f'<article class="chronology-record"><p class="metadata">{esc(item["country"])} · {esc(item["year"])}</p><h3>{esc(item["city"])}</h3><p>{esc(item["summary"])}</p></article>' for item in data["residences"])
    first = data["first_residence"]
    projects = "".join(f'<a href="{esc(item["url"])}">{esc(item["title"])}</a>' for item in data["projects"])
    return f'''<header class="page-opening coin-feature grid"><h1 class="slot label" style="--col:1;--span:2;--tcol:1;--tspan:2;--mcol:1;--mspan:4">COIN</h1><div class="slot coin-copy" style="--col:3;--span:6;--tcol:2;--tspan:5;--mcol:1;--mspan:4"><h2 class="major-title">{esc(data["name"])}</h2><p class="metadata">Founded {esc(data["founded"])}</p><div class="scientific-prose">{opening}</div>{links(data["links"])}</div><figure class="slot coin-mark" style="--col:10;--span:2;--tcol:7;--tspan:2;--mcol:2;--mspan:2"><img src="{esc(data["mark"])}" alt="{esc(data["mark_alt"])}"></figure></header>
<section class="fr-feature fr-coin"><div><p class="kicker">Eighth residence · Brazil · September 2025</p><h2>Reading galaxies in colour</h2>
<p>At our eighth residency, in Brazil, we worked on the colours of galaxies in Webb images. The project grew into our 2026 paper on SAGUI. In the interactive figure, select a region of the galaxy to see how its light varies from one filter to the next.</p>
<nav class="actions"><a href="sagui.html">Explore the data</a><a href="https://cosmostatistics-initiative.org/projects/sagui/">Team and results</a><a href="https://cosmostatistics-initiative.org/residence-programs/crp-8-08-15-sep-2025-brazil/">Residency</a><a href="leadership.html">Research leadership</a></nav></div>
<a href="sagui.html"><img src="assets/images/research/sagui-segmentation-mosaic.png" width="4200" height="2800" alt="Six colour-coded galaxy segmentations from the SAGUI paper"></a></section>
<section class="coin-residences" aria-labelledby="residences-title"><h2 class="label" id="residences-title">Early residence programmes</h2><div class="coin-chronology grid">{residences}</div></section>
<section class="coin-first grid" aria-labelledby="first-residence-title"><p class="slot metadata" style="--col:1;--span:2;--tcol:1;--tspan:1;--mcol:1;--mspan:4">{esc(first["label"])}</p><div class="slot coin-first-copy" style="--col:3;--span:7;--tcol:2;--tspan:6;--mcol:1;--mspan:4"><h2 id="first-residence-title">{esc(first["title"])}</h2><p>{esc(first["body"])}</p>{links(first["links"])}<p><a class="fr-credit" href="impact.html#cosmoabc">CosmoABC in exoplanet studies</a></p></div></section>
{branch_map(data)}'''


def ribbon():
    return """<nav class="fr-ribbon" aria-label="Research and teaching">
    <a href="methods.html">Mathematical methods</a><a href="contributions.html">Selected contributions</a><a href="leadership.html">Leadership</a>
    <a href="impact.html">Research in use</a><a href="talks.html">Talks &amp; seminars</a></nav>"""


def section_open(title, text, tag="Science across disciplines"):
    return f'<header class="fr-opening"><p class="kicker">{esc(tag)}</p><h1>{esc(title)}</h1><p>{esc(text)}</p></header>'


def render_contributions(data):
    topics = {s['id']:s for g in load("programme.json")["groups"] for s in g["sections"]}
    essays = []
    nav = []
    used = set()
    for item in data["essays"]:
        key = item["key"]
        base = {}
        if 'source' in item:
            base = data['items'][item['source']]
            used.add(item['source'])
        fig = item.get('figure',base.get('figure'))
        if fig:
            caption = (fig.get('source','')+' · ' if 'source' in fig else '') + fig['caption']
            plate = f"""<figure class="fr-plate"><a href="{esc(fig["src"])}" aria-label="Enlarge {esc(item['subject'])} figure"><img loading="lazy" src="{esc(fig['src'])}" alt="{esc(fig['alt'])}" width="{fig['width']}" height="{fig['height']}"></a><figcaption>{esc(caption)}</figcaption></figure>"""
        else:
            plate = programme_rates(topics['nuclear']['table'])
        nav.append(f'<a href="#{key}">{esc(item["subject"])}</a>')
        essays.append(f"""<article class="fr-essay" id="{key}"><div><p class="kicker">{item['year']} · {esc(item['subject'])}</p>
        <h2>{esc(item['title'])}</h2>{paragraphs(item['copy'])}
        <p class="fr-credit">{esc(item['role'])}</p>
        {links(item.get('links',base.get('links')),classes='actions')}</div>{plate}</article>""")
    more = []
    for i,item in enumerate(data["items"]):
        if i in used:
            continue
        picture = ''
        if item.get('figure'):
            picture=f"""<a href="{esc(item['figure']['src'])}">View figure</a>"""
        more.append(f"""<details class="fr-more"{attrs(id=item.get('id'))}><summary><span>{esc(item['year'])}</span>{esc(item['title'])}</summary>
        <p>{esc(item['body'])}</p>{links(item['links'],classes='actions')}{picture}</details>""")
    return (section_open('Selected contributions','I chose six results for which a figure tells much of the story, from the colours of a galactic bar to the rate at which deuterium burned in the early Universe.','Research')+
        '<nav class="fr-index" aria-label="Jump to a result">'+''.join(nav)+'</nav>'+''.join(essays)+
        '<section class="fr-also"><h2>Further reading</h2>'+''.join(more)+'</section>'+
        '<nav class="actions"><a href="methods.html">Mathematical methods</a><a href="programme.html">All 16 themes</a><a href="research.html">Research archive</a><a href="publications.html">Publication record</a><a href="impact.html">Research in use</a></nav>')


def render_impact(data):
    heading=section_open("Research in use","We developed CosmoABC to study galaxy clusters. One of its later applications was to estimate how common small planets are around young stars. Here are a few of the uses other researchers and teachers have found for our work.","Applications & teaching")
    index=''.join(f'<a href="#{d["key"]}">{label}</a>' for d,label in zip(data,("SCONCE","SPICY","CosmoABC","Bayesian models","Teddy &amp; Happy")))
    output=[heading,'<nav class="fr-index" aria-label="Work in use">'+index+'</nav>']
    for d in data:
        cases=[]
        for row in d['uses']:
            kind='Research article' if row['kind']=='Journal' else row['kind']
            cases.append(f"""<article><p class="kicker">{esc(kind)} · {esc(row['where'])}</p>
            <h3><a href="{esc(row['ref'])}">{esc(row['authors'])}</a></h3><p>{esc(row['text'])}</p></article>""")
        output.append(f"""<section class="fr-series" id="{d['key']}"><div><h2>{esc(d['title'])}</h2>
        <p><a href="{esc(d['url'])}">{esc(d['origin'])}</a></p><a class="fr-credit" href="{esc(d['here'])}">{esc(d['act'])}</a>
        </div><div>{''.join(cases)}</div></section>""")
    return ''.join(output)+"""<aside class="fr-note">I selected examples documented by December 2026. For each application I checked the authors against those of the original paper and found no overlap. Some of the later studies share authors with one another. The teaching examples follow the descriptions in the syllabi and tutorial.</aside>"""+ribbon()


def render_talks(items):
    out=[section_open("Invited talks & seminars","In these lectures and workshops I discuss how we use statistics and machine learning to study stars and galaxies. Several talks include slides or a recording.","Lectures & meetings")]
    for item in items:
        out.append(f"""<article class="fr-talk"><p class="fr-year">{esc(item['year'])}</p>
        <div><p class="kicker">{esc(item['kind'])}</p><h2>{esc(item['title'])}</h2>
        <p>{esc(item['venue'])}</p></div>{links(item['links'],classes="actions")}</article>""")
    return ''.join(out)+ribbon()


def render_gallery(plates):
    title = section_open("Research gallery", "In one of these landscapes, the height of a hill measures the brightness of a pixel. In another, it tells us how far inside a galaxy the pixel lies. I made these seven illustrations in Blender from the data and figures in our work, adding the background stars and glow for the pleasure of it.", "Data and figures")
    menu = '<nav class="fr-index" aria-label="Image index">'+''.join(f'<a href="#{p["slug"]}">{esc(p["label"].split(" · ")[0])}</a>' for p in plates)+'</nav>'
    body=[title,menu]
    for i, p in enumerate(plates,1):
        key=esc(p['slug'])
        src="assets/images/observatory/"+key
        linklist=[dict(label=p['action'],url=p['url']),dict(label=p['paper'],url=p['doi']),dict(label=p['fig'],url=p['source'])]
        body.append(f"""<section id="{key}" class="fr-essay art-essay">
        <div><p class="kicker">{i:02} &nbsp; · &nbsp; {esc(p["label"])}</p><h2>{esc(p["heading"])}</h2>
        <p>{esc(p['story'])}</p>{links(linklist,classes="actions",aria_label=p['heading'])}</div>
        <figure class="fr-plate"><a href="{src}.webp" aria-label="Open the full image of {esc(p['heading'])}"><img src="{src}.webp" srcset="{src}-small.webp 1120w, {src}.webp 2256w" sizes="(max-width: 880px) 96vw, 52vw" loading="lazy" alt="{esc(p['alt'])}" width="2256" height="1410"></a>
        <figcaption>{esc(p['encoding'])}</figcaption></figure></section>""")
    body.append('<nav class="fr-ribbon" aria-label="Related pages"><a href="index.html">Home</a><a href="programme.html">Research Programme</a><a href="index.html#explorers">Interactive figures</a><a href="#main">Back to top</a></nav>')
    return "".join(body)


def render_methods(data):
    body=[section_open("Geometry, inference & computation",data['lead'],"Research methods")]
    body.append('<nav class="fr-index" aria-label="Methods">'+''.join(f'<a href="#{r["id"]}">{esc(r["topic"])}</a>' for r in data["items"])+'</nav>')
    for row in data['items']:
        figure = f'''<figure class="fr-plate"><a href="{row['figure']}"><img src="{row['figure']}" loading="lazy" alt="{esc(row['alt'])}"></a><figcaption>{esc(row['caption'])}</figcaption></figure>'''
        if row['id']=='counts':
            figure = '''<figure class="fr-plate" id="count-law" hidden>
            <svg viewBox="0 0 486 318" role="img" aria-label="Distribution of true counts and density of measured values"></svg>
            <div class="count-adjust"><label>Dispersion parameter <i>k</i> <output for="shape"></output><input type="range" id="shape" min="2" max="40" step="1" value="5"></label>
            <label>Measurement error <i>σ</i> <output for="noise"></output><input type="range" id="noise" min="0.15" max="1.5" step="0.05" value="0.25"></label></div>
            <p class="count-stats" aria-live="polite"></p><button type="button">Reset</button>
            <figcaption>Illustrative parameters, with mean count 5. Larger k reduces the variation between galaxies. Increasing σ blurs the peaks in the lower panel. A Gaussian estimate can extend below zero even though the count cannot. Both plots show a finite range.</figcaption></figure>'''
        maths = f'<p class="identity-math">{row["formula"]}</p>' if row.get('formula') else ""
        body.append(f'''<section class="fr-essay" id="{row['id']}"><div>
          <p class="kicker">{esc(row["tag"])}</p><h2>{esc(row["title"])}</h2>
          <p>{esc(row['intro'])}</p>{maths}{paragraphs(row["body"])}
          {links(row['links'],classes="actions")}</div>{figure}</section>''')
    return ''.join(body)+ribbon()



def render_leadership():
    amounts = json.loads((CONTENT / "about.json").read_text(encoding="utf-8"))["award_usd_approx"]
    usd = {key: f"US${value:,}" for key, value in amounts.items()}
    return section_open("Research leadership","I founded the Cosmostatistics Initiative in 2014. Emille E. O. Ishida, Alberto Krone-Martins and I now co-chair COIN. At each residency we bring astronomers, statisticians and computer scientists together for a week of joint research.","COIN & astrostatistics")+f"""
    <section class="fr-feature"><div><p class="kicker">Brazil · 2025</p><h2>A week with Webb images</h2>
    <p>At our eighth COIN residency in Brazil, we had several images of each galaxy, one through each Webb filter. A patch of the galaxy that looked much like its neighbour in one image could look quite different in another.</p><p>We used the full set of colours to decide which pixels to group. I led the resulting paper on SAGUI.</p>
    <nav class="actions"><a href="coin.html">COIN residences</a><a href="https://cosmostatistics-initiative.org/projects/sagui/">Project team</a><a href="sagui.html">Explore SAGUI</a></nav></div>
    <figure class="fr-plate"><img src="assets/images/research/sagui-segmentation-mosaic.png" width="4200" height="2800" alt="Six galaxies with regions identified by their colours across filters."><figcaption>JADES galaxies. Labels identify regions separately in each galaxy. <a href="https://doi.org/10.1093/mnras/stag1062">de Souza et al. (2026)</a></figcaption></figure></section>
    <section class="fr-series" id="funding"><div><p class="kicker">Grants and fellowships</p><h2>Research funding</h2><p>Award values are approximate US dollar equivalents.</p></div><div>
    <article><p class="kicker">Principal investigator · 2025–2029</p><h3>Hyperspectral Image Segmentation at Scale</h3><p><strong>CNPq, Brazil · {usd['cnpq']}</strong></p><p>A hyperspectral camera records a spectrum at each point in an image. I study how to group points with similar spectra when the image is too large to compare every pair directly.</p><nav class="actions"><a href="capivara.html">Explore the MaNGA example</a></nav></article>
    <article><p class="kicker">Principal investigator · 2021–2023</p><h3>MESCAL</h3><p><strong>National Natural Science Foundation of China · {usd['mescal']}</strong></p><p>In MESCAL (Multidimensional Exploration of Stellar Clusters via Automated Learning) we combined several measurements of each star to search for clusters in survey catalogues.</p><nav class="actions"><a href="https://www.kicc.cam.ac.uk/files/research_talk_rafael_2023_cambridge.pdf">Lecture slides</a></nav></article>
    <article><h3>Talent awards and fellowship</h3><p><strong>CAS Talents Programme · {usd['cas']}</strong><br>Chinese Academy of Sciences, 2021–2023</p><p><strong>Shanghai Talents Programme · {usd['shanghai']}</strong><br>Shanghai Municipality, 2017–2020</p><p><strong>MTA Fellowship · {usd['mta']}</strong><br>Hungarian Academy of Sciences, 2014–2016</p></article></div></section>
    <section class="fr-series"><div><p class="kicker">Professional service</p><h2>Astrostatistics across disciplines</h2></div><div>
    <article><h3>International Statistical Institute</h3><p>I chair the <a href="https://isi-web.org/nl/node/149">Astrostatistics Special Interest Group</a>. From 2016 to 2023 I served as Vice-President for Development of the International Astrostatistics Association.</p></article>
    <article><h3>Teaching and supervision</h3><p>At Hertfordshire I taught machine learning and statistical methods to master’s students. My research students have led papers on fitting galaxy profiles, masking contaminating sources and removing noise from images.</p>
    <nav class="actions"><a href="people.html">Students and their work</a><a href="impact.html#book">Courses using our book</a><a href="cv.html">Full CV</a></nav></article>
    </div></section>"""+ribbon()



def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if rendered HTML is stale")
    args = parser.parse_args()

    site = load("site.json")
    profile = load("profile.json")
    publications = load("publications.json")
    programme = load("programme.json")
    replace_main(ROOT / "programme.html", "programme", render_programme(programme, publications), check=args.check)
    replace_main(ROOT / "contact.html", "profile", render_contact(profile), check=args.check)
    replace_generated(ROOT / "publications.html", "programme", archive_index(programme), check=args.check)
    software = load("software.json")
    writing = load("writing.json")
    home = load("home.json")
    research = load("research.json")
    about = load("about.json")
    people = load("people.json")
    coin = load("coin.json")
    contributions = load("contributions.json")

    software_markup, software_count = software_rows(software)
    people_markup, mentoring_count, teaching_count = render_people(people)
    writing_markup, writing_count = render_writing(writing)

    replace_generated(ROOT / "publications.html", "publications", publication_rows(publications), check=args.check)
    render_publication_summary(ROOT / "publications.html", len(publications), check=args.check)
    replace_generated(ROOT / "software.html", "software", software_markup, check=args.check)
    replace_main(ROOT / "index.html", "home", render_home(home, programme, len(publications)), check=args.check)
    replace_main(ROOT / "research.html", "research", render_research(research), check=args.check)
    replace_main(ROOT / "about.html", "about", render_about(about, writing), check=args.check)
    replace_main(ROOT / "people.html", "people", people_markup, check=args.check)
    # Use a page-level marker distinct from the legacy archive-only `writing`
    # marker so the first migration replaces the complete main region.
    replace_main(
        ROOT / "writing.html", "writing-page", writing_markup,
        check=args.check, source="writing",
    )
    replace_main(ROOT / "coin.html", "coin", render_coin(coin), check=args.check)
    replace_main(ROOT / "contributions.html", "contributions", render_contributions(contributions), check=args.check)

    replace_main(ROOT / "impact.html", "impact", render_impact(load("impact.json")), check=args.check)
    replace_main(ROOT / "talks.html", "talks", render_talks(load("talks.json")), check=args.check)
    from render_cv import render as render_academic_cv
    replace_main(ROOT / "cv.html","cv-reader",render_academic_cv(),check=args.check,source="cv-reader")
    replace_main(ROOT / "gallery.html","plates",render_gallery(load("home.json")["gallery"]),source="home",check=args.check)
    replace_main(ROOT / "methods.html","methods",render_methods(load("methods.json")),check=args.check)
    replace_main(ROOT / "leadership.html", "leadership", render_leadership(), check=args.check, source="about")
    for page_name in VISITOR_PAGES:
        replace_chrome(ROOT / page_name, site, profile, check=args.check)

    mode = "verified" if args.check else "rendered"
    print(
        f"Static content {mode}: {len(publications)} publications, "
        f"{software_count} software projects, {writing_count + 1} writing works, "
        f"{len(about['appointments'])} appointments, {mentoring_count} mentoring records, "
        f"{teaching_count} teaching records"
    )


if __name__ == "__main__":
    main()
