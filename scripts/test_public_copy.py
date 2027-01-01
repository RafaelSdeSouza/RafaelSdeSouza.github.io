from html import escape
import unittest
import tempfile
import re
from pathlib import Path
from lint_public_copy import FORBIDDEN, SOFTWARE_NAMES, VisibleText, classify, lint_tree
from public_site import ROOT, config_text, local_path, public_files


class PublicCopyTests(unittest.TestCase):
    def test_approved_home_and_scientific_figure(self):
        home = (ROOT / "index.html").read_text()
        self.assertIn("sagui-segmentation-mosaic.png",home)
        self.assertIn("Recent work",home)
        self.assertIn("Explore the Galaxy Atlas",(ROOT / "software.html").read_text())
        self.assertIn("programme.html",home)
        self.assertIn("All 142 scholarly works",home)
        self.assertIn("Chair of the ISI",home)
        self.assertIn("home-nebula-contours.jpg",home)
        self.assertIn("Voronoi binning",(ROOT / "contributions.html").read_text())

    def test_art_fiction_and_experiment(self):
        import json
        home = (ROOT / 'index.html').read_text()
        bio = json.loads((ROOT/'content/home.json').read_text())
        self.assertEqual(home.count(bio['statement']),1)
        self.assertIn('href="writing.html">Writing</a>',home.split('</header>')[0])
        self.assertIn('id="writing"',home)
        writing = (ROOT / 'writing.html').read_text()
        self.assertIn('id="city-dial"',writing)
        for work in json.loads((ROOT/'content/writing.json').read_text())['works']:
            self.assertIn(work['title'],writing)
            self.assertIn(work['url'],writing)
        for name in ['index.html','research.html','programme.html']:
            page = (ROOT/name).read_text()
            self.assertIn('href="line-profiles.html"',page)
            self.assertNotIn('d3.v5.',page)
        files = public_files()
        self.assertTrue({'line-profiles.js','line-profiles.html','assets/vendor/d3.v5.9.2.min.js'} <= files)

    def test_comparison_and_programme_navigation(self):
        import json
        home = (ROOT / 'index.html').read_text()
        data = json.loads((ROOT / 'content/home.json').read_text())
        programme = json.loads((ROOT / 'content/programme.json').read_text())
        page = (ROOT / 'programme.html').read_text()
        people = (ROOT / 'people.html').read_text()
        for scope in ('webb', 'hubble'):
            image = data['observation'][scope]
            self.assertTrue((ROOT / image).is_file())
            self.assertIn(image, people)
        self.assertNotIn(data['observation']['webb'],home)
        self.assertNotIn(data['observation']['hubble'],home)
        self.assertNotIn('data-compare',home)
        self.assertIn('data-rotation',home)
        self.assertIn('<dialog id="compare"', people)
        self.assertIn('type="range"', people)
        contributions = json.loads((ROOT / 'content/contributions.json').read_text())
        self.assertEqual([item['year'][:4] for item in contributions['items'][:5]], ['2026']*5)
        self.assertEqual(sum(len(g['sections']) for g in programme['groups']),16)
        self.assertEqual(programme['groups'][0]['sections'][0]['id'],'line-profiles')
        for item in data['features']:
            self.assertIn(item['url'],home)
            self.assertIn('2026',item['label'])
        self.assertIn(data['observation']['credit'], people)
        for group in programme['groups']:
            self.assertIn('programme.html#' + group['slug'], home)
            self.assertIn('id="' + group['slug'] + '"', page)
            self.assertIn(group['diagram']+'.svg', home)

    def test_illustrated_gallery_and_titles(self):
        import json
        home = (ROOT / 'index.html').read_text()
        gallery = json.loads((ROOT/'content/home.json').read_text())['gallery']
        self.assertEqual(len(gallery),7)
        for plate in gallery:
            asset = 'assets/images/observatory/'+plate['slug']+'.webp'
            self.assertTrue((ROOT/asset).is_file())
            self.assertIn(asset,home)
            self.assertIn(escape(plate['url']),home)
        self.assertIn('Pause gallery',home)
        self.assertIn('Previous illustration',home)
        self.assertIn('Next illustration',home)

    def test_programme_evidence(self):
        import json
        topics=json.loads((ROOT/'content/programme.json').read_text())
        by_id={x['id']:x for g in topics['groups'] for x in g['sections']}
        self.assertNotIn('deSouza2026radialpaths', by_id['models']['examples'])
        self.assertIn('deSouza_2025',by_id['models']['examples'])
        self.assertIn('deSouzaBunk2026spectropath',by_id['line-profiles']['examples'])
        for t in by_id.values():
            self.assertNotIn('?',t['title'])
            self.assertTrue(t['examples'])
            self.assertTrue(set(t['examples']).issubset(t['records']))
            self.assertTrue(t['paragraphs'])

    def test_depth_relief_uses_paired_synthetic_examples(self):
        page = (ROOT / 'programme.html').read_text()
        self.assertIn('Synthetic example', page)
        for count in (1,2):
            asset = f'assets/images/observatory/radial-depth-{count}.webp'
            self.assertTrue((ROOT / asset).is_file())
            self.assertIn(asset, page)
            self.assertIn(f'data-centres="{count}"',page)

    def test_programme_connects_publications(self):
        import json
        page=(ROOT / "programme.html").read_text()
        archive=(ROOT / "publications.html").read_text()
        data=json.loads((ROOT / "content/programme.json").read_text())
        self.assertEqual(len(data["groups"]),4)
        for group in data["groups"]:
            for item in group["sections"]:
                self.assertIn('id="'+item["id"]+'"',page)
                self.assertIn('publications.html?topic='+item["id"],page)
                self.assertIn('value="'+item["id"]+'"',archive)
        self.assertNotIn('data-topics=""',archive)

    def test_home_makes_room_for_scientific_programme(self):
        page=(ROOT / "index.html").read_text()
        for link in ("people.html","contributions.html","writing.html","programme.html","cv.html","contact.html"):
            self.assertIn('href="'+link+'"',page)
        self.assertIn('Open AMADA',(ROOT / 'software.html').read_text())
        self.assertIn('From a master’s project',(ROOT / 'people.html').read_text())
        self.assertIn('I have always been drawn',(ROOT / 'about.html').read_text())

    def test_research_opening_order_and_scientific_corrections(self):
        research = (ROOT / 'research.html').read_text()
        self.assertIn('A spectrum, a list of counts and a map', research)
        self.assertIn('Path signatures of spectral lines', research)
        self.assertNotIn('class="question-pair grid"', research)
        self.assertNotIn('class="research-jumps"', research)
        self.assertNotIn('class="recurring-index"', research)
        self.assertRegex(research, r'<span>Recent</span>\s*<i[^>]*></i>\s*<span>Early</span>')
        expected = ['current-work',
                    'spectropath', 'radialpaths', 'resolved-current', 'jplus', 'resolved-galaxies',
                    'galaxy-populations', 'milky-way', 'transients', 'survey-calibration',
                    'nuclear-astrophysics', 'probability-models', 'cosmology',
                    'first-stars', 'cosmic-magnetism']
        positions = [research.index(f'id="{anchor}"') for anchor in expected]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('binomial regression for star-formation activity and metal enrichment', research)
        self.assertNotIn('one or several Population III stars', research)
        self.assertIn('https://doi.org/10.1051/0004-6361/201834453', research)
        self.assertIn('treated spectroscopic follow-up as a sequential decision', research)

    def test_research_folio_is_static_and_uses_existing_figures(self):
        research = (ROOT / 'research.html').read_text()
        self.assertEqual(len(re.findall(r'<article\b', research)), 14)
        self.assertEqual(len(re.findall(r'<figure\b', research)), 7)
        for asset in ('spectropath-toy-case.png', 'radialpaths-multicentre-construction.png',
                      'capivara-segmentation.png', 'milky-way.png', 'book-cover-bayesian-models.jpg',
                      'spectral-classification.png', 'cosmic-structure.png'):
            self.assertIn(asset, research)
        terminal = re.search(r'<section class="object-section grid research-terminal-index">.*?</section>', research, re.S).group()
        domain_index = re.search(r'<ol class="domain-sequence".*?</ol>', terminal, re.S).group()
        self.assertEqual(len(re.findall(r'<a\b', domain_index)), 6)
        self.assertNotIn('noindex', research)
        self.assertIn('styles.css?v=', research)
        self.assertNotIn('assets/css/research-folio.css', research)

    def test_writing_attribution_and_exact_excerpt(self):
        excerpt = 'The hour arrives.<br>Rain has passed.<br>The air is cool and shimmering with ions.'
        self.assertIn(excerpt, (ROOT / "index.html").read_text())
        for name in ('writing.html',):
            text = (ROOT / name).read_text()
            # A no-wrap span may control line breaking without changing the excerpt.
            text = re.sub(r'</?span\b[^>]*>', '', text)
            self.assertIn(excerpt, text)
        writing = (ROOT / 'writing.html').read_text()
        catalogue = (ROOT / 'content/writing.json').read_text()
        self.assertIn('Rafael S. de Souza', catalogue)
        self.assertIn('Emille E. O. Ishida', catalogue)
        self.assertIn('Alberto Krone-Martins', catalogue)
        self.assertIn('72(10), 1137–1145', catalogue)
        self.assertIn('A Journey into the Void', catalogue)
        self.assertNotIn('class="writing-lede"', writing)

    def test_coin_content_is_static_and_leadership_remains_on_about(self):
        coin = (ROOT / 'coin.html').read_text()
        self.assertIn('COIN is co-led by Emille E. O. Ishida, Alberto Krone-Martins and me.', coin)
        self.assertIn('From Lisbon to COSMOABC', coin)
        self.assertNotIn('data-site-list="leadership"', coin)
        about = (ROOT / 'about.html').read_text()
        for role in ('Founder and Co-Chair', 'Vice-President for Development', '2016–2023', 'Current', '>Chair</p>'):
            self.assertIn(role, about)
        self.assertNotIn('>Member</p>', about)

    def test_required_banned_phrases(self):
        for phrase in ("127.0.0.1", "localhost", "authored-atlas", "internal review", "typography comparison"):
            self.assertIn(phrase, FORBIDDEN)

    def test_about_biographical_folio_and_appointment_source(self):
        import json
        from render_static_content import appointment_rows
        about = (ROOT / 'about.html').read_text()
        about_data = json.loads((ROOT / 'content/about.json').read_text())
        self.assertIn(appointment_rows(about_data['appointments']), about)
        self.assertRegex(about, r'<h1 class="label slot"[^>]*id="about-title">Bio</h1>')
        self.assertIn('<title>Bio — Rafael S. de Souza</title>', about)
        self.assertIn(about_data['opening']['biography'][0], about)
        self.assertIn('id="career"', about)
        self.assertIn('id="created-title"', about)
        self.assertIn('id="service-title"', about)
        for asset in ('rafael-de-souza.jpg', 'coin-2024.png', 'book-cover-bayesian-models.jpg'):
            self.assertIn(asset, about)
        for fact in ('Direct-entry PhD in Astrophysics', 'BSc in Astronomy', 'Origin of Cosmic Magnetic Fields',
                     'Cosmic Acceleration', 'PROSE Award', 'Outstanding Publication in Astrostatistics',
                     'Visiting Scholar', 'Hyperspectral Image Segmentation at Scale', 'Short bio'):
            self.assertIn(fact, about)
        current = re.search(r'<section class="archive-section bio-current".*?</section>', about, re.S).group()
        self.assertNotIn('Senior Lecturer', current)
        self.assertNotIn('>Visiting Professor</p>', current)
        self.assertIn('chair the Astrostatistics Special Interest Group', about)
        self.assertEqual(about.count('class="archive-record grid appointment"'), 8)
        self.assertEqual(about.count('class="current-record grid"'), 5)
        self.assertEqual(about.count('class="archive-record grid recognition-record"') + about.count('class="recognition-book grid"'), 8)
        self.assertNotIn('compact-writing', about)
        self.assertNotIn('Beyond the Rainbow', about)
        self.assertNotIn('noindex', about)
        self.assertIn('styles.css?v=', about)
        self.assertNotIn('assets/css/about-folio.css', about)
        for page in ('index.html', 'research.html'):
            self.assertNotIn('assets/css/about-folio.css', (ROOT / page).read_text())

    def test_current_bio_facts_are_reconciled_across_sources(self):
        import json
        about_data = json.loads((ROOT / 'content/about.json').read_text())
        profile_data = json.loads((ROOT / 'content/profile.json').read_text())
        cv_data = json.loads((ROOT / 'content/cv.json').read_text())

        current = {(item['name'], item['role'], item['years']) for item in about_data['current']}
        self.assertIn(('University of Hertfordshire', 'Visiting Scholar', 'Current'), current)
        self.assertIn(('Federal University of Rio Grande do Sul', 'Visiting Scholar', '2025–present'), current)
        self.assertIn(('ISI Astrostatistics Special Interest Group', 'Chair', 'Current'), current)
        self.assertFalse(any(role in ('Senior Lecturer', 'Visiting Professor') for _, role, _ in current))

        affiliations = {(item['institution'], item['role']) for item in profile_data['affiliations']}
        self.assertIn(('University of Hertfordshire', 'Visiting Scholar'), affiliations)
        self.assertIn(('Federal University of Rio Grande do Sul', 'Visiting Scholar'), affiliations)

        positions = {(item['institution'], item['role'], item['years']) for item in cv_data['positions']}
        self.assertIn(('University of Hertfordshire', 'Visiting Scholar', 'Current'), positions)
        self.assertIn(('University of Hertfordshire', 'Senior Lecturer', '2023–September 2024'), positions)
        self.assertIn(('Federal University of Rio Grande do Sul', 'Visiting Scholar', '2025–present'), positions)

        service = {(item['organisation'], item['role'], item.get('years')) for item in cv_data['service_outreach']}
        self.assertIn(('ISI Astrostatistics Special Interest Group', 'Chair', 'Current'), service)
        self.assertIn(('International Astrostatistics Association', 'Vice-President for Development', '2016–2023'), service)

    def test_software_headings_are_detectable(self):
        for name in SOFTWARE_NAMES:
            parser = VisibleText()
            parser.feed(f'<h3><a href="#paper">{name}</a></h3>')
            self.assertEqual(parser.headings, [("h3", name)])

    def test_visible_attributes_are_scanned(self):
        parser = VisibleText()
        parser.feed('<img alt="Internal review"><input placeholder="View STIX candidate"><button aria-label="Typography comparison">Open</button>')
        parser.flush()
        self.assertIn("Internal review", parser.units)
        self.assertIn("View STIX candidate", parser.units)
        self.assertIn("Typography comparison", parser.units)

    def test_scientific_candidate_is_not_blanket_exception(self):
        self.assertIsNotNone(classify("candidate", "an evolving transient candidate pool"))
        self.assertIsNone(classify("candidate", "View STIX candidate"))
        self.assertIsNone(classify("review", "review surfaces"))

    def test_public_inventory_has_no_development_pages(self):
        files = public_files()
        self.assertEqual(len([name for name in files if name.endswith('.html')]), 32)
        for page in ("gallery.html","methods.html","leadership.html","impact.html","talks.html"):
            self.assertIn(page, files)
        self.assertIn("amada/index.html", files)
        self.assertIn("harmonic-polygons/index.html", files)
        for name in ("index.html", "programme.html", "research.html"):
            self.assertNotIn("harmonic-polygons/", (ROOT/name).read_text())
        self.assertEqual(local_path("index.html", "harmonic-polygons/"), "harmonic-polygons/index.html")
        self.assertEqual(local_path("index.html", "amada/"), "amada/index.html")
        self.assertEqual(local_path("amada/index.html", "/"), "index.html")
        self.assertFalse(any(name.startswith(("design/", "docs/", "scripts/", "CV_rafael_2026/")) for name in files))
        self.assertIn("assets/cv/references.bib", files)
        self.assertIn("assets/cv/cv.pdf", files)
        self.assertFalse(any(name.startswith("content/") for name in files))

    def test_pages_exclusions_are_enforced(self):
        self.assertFalse((ROOT / ".nojekyll").exists())
        self.assertEqual((ROOT / "_config.yml").read_text(), config_text())

    def test_lint_rejects_public_review_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for fragment in ('<p>Internal review</p>', '<img alt="View STIX candidate">',
                             '<a href="http://127.0.0.1:5189">Open</a>',
                             '<p>This page showcases our design.</p>'):
                with self.subTest(fragment=fragment):
                    (root / 'research.html').write_text(fragment)
                    self.assertTrue(lint_tree(root)[0])

    def test_project_heading_rule_is_research_specific(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in SOFTWARE_NAMES:
                with self.subTest(name=name):
                    (root / 'research.html').write_text(f'<h3><a href="#paper">{name}</a></h3>')
                    self.assertTrue(lint_tree(root)[0])
            (root / 'research.html').write_text('<h3>Spectra as ordered geometric objects</h3>')
            (root / 'software.html').write_text('<h3>spectropath</h3>')
            self.assertEqual(lint_tree(root)[0], [])


if __name__ == "__main__":
    unittest.main()
