"""Checks for evidence, deep links and private material."""
from html.parser import HTMLParser
import unittest
import json
from urllib.parse import urlsplit,unquote
from public_site import ROOT,local_path,public_files

class Markup(HTMLParser):
    def __init__(self,name):
        super().__init__()
        self.ids=set()
        self.urls=[]
        self.feed((ROOT / name).read_text())
    def handle_starttag(self,tag,pairs):
        attrs=dict(pairs)
        if "id" in attrs:self.ids.add(attrs["id"])
        if tag=="a" and "href" in attrs:self.urls.append(attrs["href"])

class PortfolioChecks(unittest.TestCase):
    def test_anchor_targets(self):
        pages={f:Markup(f) for f in public_files() if f.endswith(".html") and "/" not in f}
        broken=[]
        for p,d in pages.items():
            for u in d.urls:
                a=urlsplit(u)
                if not a.fragment or a.scheme or a.netloc:continue
                t=local_path(p,u) or p
                if t in pages and unquote(a.fragment) not in pages[t].ids:broken.append((p,u))
        self.assertEqual(broken,[])
    def test_evidence(self):
        records=json.loads((ROOT / "content/impact.json").read_text())
        citations=[r for entry in records for r in entry["uses"]]
        self.assertEqual(sum(c["kind"]=="Journal" for c in citations),6)
        self.assertEqual(sum(c["kind"]=="Conference abstract" for c in citations),1)
        self.assertEqual(len({c["ref"] for c in citations}),len(citations))
        links=Markup("impact.html").urls
        for c in citations:
            self.assertTrue(c["ref"].startswith("https://"))
            self.assertIn(c["ref"],links)
    def test_private_files_absent(self):
        for f in public_files():
            self.assertNotIn("Cambridge_",f)
            if f.endswith('.html'):
                page=(ROOT/f).read_text()
                for phrase in ("LG51786","search_authors","Research plans for Cambridge"):
                    self.assertNotIn(phrase,page,f)
    def test_figures(self):
        m=Markup('contributions.html')
        for key in ("sagui","capivara","supernovae","sconce","sagittarius","deuterium","temperature"):
            self.assertIn(key,m.ids)
        self.assertEqual((ROOT / 'contributions.html').read_text().count('data-temp='),20)


    def test_awards(self):
        awards=json.loads((ROOT / "content/about.json").read_text())['award_usd_approx']
        page=(ROOT / 'leadership.html').read_text()
        self.assertIn("approximate US dollar equivalents",page)
        for name in ("cnpq","mescal","cas","shanghai","mta"):
            self.assertEqual(page.count(f"US${awards[name]:,}"),1)

    def test_complete_catalogue_art_and_tutorials(self):
        records=json.loads((ROOT/'content/software.json').read_text())
        projects=records['published']+records['systems']
        self.assertEqual(len(set(r['logo'] for r in projects)),24)
        page=(ROOT/'software.html').read_text()
        self.assertEqual(page.count('class="project-mark"'),24)
        for r in projects:
            self.assertIn(r["logo"],page)
            self.assertTrue((ROOT/r["logo"]).is_file())
            self.assertIn(r['getting_started_url'],Markup('software.html').urls)
    def test_gallery_and_mathematics(self):
        data=json.loads((ROOT/'content/home.json').read_text())
        self.assertEqual({v['slug'] for v in data['gallery']},{'sagui','radialpaths','spectropath','sconce','counts','forest','capivara'})
        self.assertIn("methods.html",Markup("index.html").urls)
        self.assertIn("methods.html",Markup("programme.html").urls)
        self.assertIn("counts",Markup("methods.html").ids)
        for name in ["shape","noise","count-law","regression","geometry","simulation","paths","ridges"]:
            self.assertIn(name,Markup("methods.html").ids)
