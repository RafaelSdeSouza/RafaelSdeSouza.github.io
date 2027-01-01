#!/usr/bin/env python3
"""Regression checks for the static site and its production content."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
PAGES = ["gallery.html", "methods.html", "leadership.html", "impact.html", "talks.html", 
    "index.html", "programme.html", "line-profiles.html", "sconce.html", "radialpaths.html", "spectropath.html", "sagui.html", "capivara.html", "research.html", "contributions.html", "publications.html",
    "software.html", "people.html", "about.html", "writing.html", "coin.html",
    "contact.html", "cv.html", "projects.html",
]
PRIMARY_PAGES = [name for name in PAGES if name not in {"projects.html"}]
CANONICAL_ROOT = "https://rafaelsdesouza.com.br"
LEGACY_ANCHORS = {
    "index.html": {"home"},
    "research.html": {"research-interest-grid", "research-application-grid", "research-video-grid", "videos"},
    "publications.html": {"publications", "publication-search", "publication-count", "publication-list"},
    "software.html": {"software-grid"},
    "writing.html": {"writing-grid"},
}
PROSE_RED_FLAGS = (
    "scientific software makes a statistical argument inspectable",
    "software turns statistical methods into research infrastructure",
    "research infrastructure",
    "intellectual architecture",
    "scientific ecosystem",
    "methodological frontier",
    "research engine",
    "platform for discovery",
    "scientific machinery",
    "innovation pipeline",
    "knowledge infrastructure",
    "interpretive layer",
    "interpretive record",
    "research architecture",
    "building scientific communities",
    "these works were selected because",
    "the list is interpretive",
    "projects are labelled here",
)


class ReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.references: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag in {"a", "link", "script"}:
            value = values.get("href") or values.get("src")
            if value:
                self.references.append(value)
        elif tag == "img" and values.get("src"):
            self.references.append(values["src"] or "")


def check_local_reference(page: Path, reference: str) -> str | None:
    parsed = urlsplit(reference)
    if parsed.scheme or parsed.netloc or reference.startswith(("mailto:", "#")):
        return None
    target = (page.parent / parsed.path).resolve()
    if not target.exists():
        return f"{page.name}: missing local target {reference}"
    return None


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def main() -> None:
    errors: list[str] = []
    for name in PAGES:
        page = ROOT / name
        if not page.exists():
            errors.append(f"missing page: {name}")
            continue
        text = page.read_text(encoding="utf-8")
        parser = ReferenceParser()
        parser.feed(text)
        for reference in parser.references:
            error = check_local_reference(page, reference)
            if error:
                errors.append(error)
        if "�" in text:
            errors.append(f"{name}: replacement character found")
        if name in PRIMARY_PAGES and not re.search(r'<meta name="viewport"', text):
            errors.append(f"{name}: missing viewport metadata")
        if name in PRIMARY_PAGES:
            nav = re.search(r'<nav class="[^"]*\bsite-nav\b[^"]*"[^>]*>([\s\S]*?)</nav>', text)
            labels = re.findall(r'<a[^>]*>([^<]+)</a>', nav.group(1)) if nav else []
            if labels != ['Research', 'Publications', 'Software', 'People &amp; Teaching', 'COIN', 'Writing', 'Bio', 'Contact']:
                errors.append(f"{name}: incorrect primary navigation {labels}")
            if "Software Atlas" in text:
                errors.append(f"{name}: obsolete Software Atlas label")
            canonical = re.search(r'<link rel="canonical" href="([^"]+)"', text)
            if not canonical or not canonical.group(1).startswith(CANONICAL_ROOT):
                errors.append(f"{name}: missing or incorrect canonical URL")
            for property_name in ("og:title", "og:description", "og:url"):
                if f'property="{property_name}"' not in text:
                    errors.append(f"{name}: missing {property_name}")

        for anchor in LEGACY_ANCHORS.get(name, set()):
            if not re.search(rf'\bid="{re.escape(anchor)}"', text):
                errors.append(f"{name}: missing legacy anchor #{anchor}")

    for name in [
        "profile.json", "site.json", "home.json", "research.json", "about.json",
        "people.json", "writing.json", "coin.json", "contributions.json",
        "software.json", "publications.json",
    ]:
        with (ROOT / "content" / name).open(encoding="utf-8") as handle:
            json.load(handle)

    publications = json.loads((ROOT / "content/publications.json").read_text(encoding="utf-8"))
    if len(publications) != 142:
        errors.append(f"expected 142 publications, found {len(publications)}")
    publication_html = (ROOT / "publications.html").read_text(encoding="utf-8")
    rendered_publications = publication_html.count('class="catalogue-row grid publication-row"')
    if rendered_publications != len(publications):
        errors.append(f"expected {len(publications)} static publication rows, found {rendered_publications}")
    software = json.loads((ROOT / "content/software.json").read_text(encoding="utf-8"))
    software_counts = tuple(len(software[key]) for key in ("published", "systems", "development"))
    if software_counts != (18, 6, 0):
        errors.append(f"expected software counts 18/6/0, found {software_counts}")
    rendered_software = (ROOT / "software.html").read_text(encoding="utf-8").count('class="catalogue-row grid software-row"')
    if rendered_software != sum(software_counts):
        errors.append(f"expected {sum(software_counts)} static software rows, found {rendered_software}")

    people = json.loads((ROOT / "content/people.json").read_text(encoding="utf-8"))
    expected_mentoring = sum(len(group["records"]) for group in people["groups"])
    people_html = (ROOT / "people.html").read_text(encoding="utf-8")
    if people_html.count('class="mentor-row grid"') != expected_mentoring:
        errors.append("static mentoring rows do not match content/people.json")
    if people_html.count('class="catalogue-row grid teaching-row"') != len(people["teaching"]):
        errors.append("static teaching rows do not match content/people.json")

    writing = json.loads((ROOT / "content/writing.json").read_text(encoding="utf-8"))
    expected_writing_archive = sum(not work.get("featured") for work in writing["works"])
    writing_html = (ROOT / "writing.html").read_text(encoding="utf-8")
    if writing_html.count('class="writing-item ') != expected_writing_archive:
        errors.append("static Writing archive does not match content/writing.json")

    research = json.loads((ROOT / "content/research.json").read_text(encoding="utf-8"))
    if research.get("current_questions"):
        errors.append("Only released research may appear on the site")
    if len(research.get("domains", [])) != 6:
        errors.append("Research must preserve the six-domain index")
    research_html = (ROOT / "research.html").read_text(encoding="utf-8")
    expected_research_entries = len(research["current_work"]) + len(research["trajectory"])
    if research_html.count('class="object-section grid scientific-object ') != expected_research_entries:
        errors.append("static Research entries do not match content/research.json")
    software_url_fields = (
        "paper_url", "docs_url", "getting_started_url", "github_url",
        "release_url", "registry_url", "notebook_url", "arxiv_url",
    )
    for group in ("published", "systems", "development"):
        for project in software[group]:
            name = project["name"]
            if "links" in project:
                errors.append(f"{name}: legacy generic links array is not allowed")
            urls = {
                field: project[field]
                for field in software_url_fields
                if project.get(field)
            }
            for field, url in urls.items():
                parsed = urlsplit(url)
                if parsed.scheme not in {"https", "http"} or not parsed.netloc:
                    errors.append(f"{name}: {field} is not an absolute URL")
                if "/HEAD/" in parsed.path:
                    errors.append(f"{name}: {field} uses HEAD instead of a stable branch")
                if parsed.path.endswith(".md"):
                    errors.append(f"{name}: {field} exposes a browser-facing .md URL")
                if re.search(r"/(blob|raw)/(main|master|HEAD)/articles/", parsed.path):
                    errors.append(f"{name}: {field} infers a root-level GitHub articles path")
            github_url = project.get("github_url")
            if github_url:
                parsed = urlsplit(github_url)
                if (
                    parsed.netloc.lower() != "github.com"
                    or not re.fullmatch(r"/[^/]+/[^/]+/?", parsed.path)
                    or parsed.query
                    or parsed.fragment
                ):
                    errors.append(f"{name}: github_url must point to a repository root")
            normalized = [
                url.rstrip("/")
                for url in urls.values()
            ]
            if len(normalized) != len(set(normalized)):
                errors.append(f"{name}: duplicate software actions resolve to the same destination")

    capivara = next(
        project for project in software["published"]
        if project["name"] == "CAPIVARA"
    )
    expected_capivara_urls = {
        "paper_url": "https://doi.org/10.1093/mnras/staf688",
        "docs_url": "https://rafaelsdesouza.com.br/capivara/",
        "getting_started_url": "https://rafaelsdesouza.com.br/capivara/articles/getting-started.html",
        "github_url": "https://github.com/RafaelSdeSouza/capivara",
    }
    for field, expected in expected_capivara_urls.items():
        if capivara.get(field) != expected:
            errors.append(f"CAPIVARA: expected {field}={expected}")
    homepage_marks = [item["name"] for item in software["published"] if item.get("homepage")]
    expected_homepage_marks = {"DRACULA", "SCONCE-SCMS", "CAPIVARA", "SAGUI", "PowerSpectR", "Lightstack"}
    if len(homepage_marks) != 6 or set(homepage_marks) != expected_homepage_marks:
        errors.append(f"expected homepage marks {expected_homepage_marks}, found {homepage_marks}")

    expected_software_order = sorted(
        [project for group in ("published", "systems", "development") for project in software[group]],
        key=lambda project: -(int(project["year"]) if project.get("year") else -1),
    )
    software_html = (ROOT / "software.html").read_text(encoding="utf-8")
    rendered_positions = [
        software_html.find(f'id="{slugify(project["name"])}"')
        for project in expected_software_order
    ]
    if any(position < 0 for position in rendered_positions) or rendered_positions != sorted(rendered_positions):
        errors.append("Software catalogue is not rendered in reverse chronological order")

    visible_pages = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in PRIMARY_PAGES)
    structured_prose = "\n".join(
        (ROOT / "content" / name).read_text(encoding="utf-8")
        for name in (
            "site.json", "home.json", "research.json", "about.json", "people.json",
            "writing.json", "coin.json", "contributions.json", "software.json",
        )
    )
    prose_corpus = f"{visible_pages}\n{structured_prose}".lower()
    for phrase in PROSE_RED_FLAGS:
        if phrase in prose_corpus:
            errors.append(f"editorial red flag remains: {phrase!r}")
    if "assets/images/coin.png" in visible_pages:
        errors.append("legacy COIN mark is still displayed")
    if re.search(r"Loading (?:publications|software|supervision|teaching|writing)", visible_pages, re.IGNORECASE):
        errors.append("primary catalogue content still exposes a loading placeholder")
    if "JavaScript is required to display" in visible_pages or "JavaScript is required to load" in visible_pages:
        errors.append("primary catalogue content still depends on JavaScript")
    if "data-profile-link" in visible_pages:
        errors.append("profile link without a static href remains")
    if "fetch(" in (ROOT / "script.js").read_text(encoding="utf-8"):
        errors.append("primary content must not be fetched at runtime")
    rendered_coin_marks = len(re.findall(r'<img[^>]+src="assets/images/coin-2024\.png"', visible_pages))
    if rendered_coin_marks != 3:
        errors.append("current COIN mark should appear on Home, About and COIN")
    about_data = json.loads((ROOT / "content/about.json").read_text(encoding="utf-8"))
    about = (ROOT / "about.html").read_text(encoding="utf-8")
    if 'assets/images/rafael-de-souza.jpg' not in about:
        errors.append("About is missing the approved portrait")
    if about.count('class="archive-record grid appointment"') != len(about_data["appointments"]):
        errors.append("About must contain all eight appointments")
    if "four methodological programmes" in visible_pages.lower():
        errors.append("obsolete four-programme research architecture remains visible")

    if errors:
        raise SystemExit("Site checks failed:\n- " + "\n- ".join(errors))
    print("Site checks passed")
    print(f"pages checked: {len(PAGES)}")
    print("publications: 142")
    print("software: 18 packages / 6 systems")


if __name__ == "__main__":
    main()
