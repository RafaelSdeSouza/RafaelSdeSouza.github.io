"""Checks for public content and routes to learning materials."""
import html
import json
import unittest
from public_site import ROOT, public_files
from render_static_content import VISITOR_PAGES, slugify

class VisitorTests(unittest.TestCase):
    def test_identity(self):
        for page in VISITOR_PAGES:
            source=(ROOT/page).read_text()
            bar=source.split('class="slot site-name"',1)[1].split('</a>',1)[0]
            self.assertIn('>Rafael S. de Souza<', bar)
            self.assertIn('assets/images/favicon.png',bar)
        for page in ('index.html','about.html'):
            self.assertIn('Pão de Açúcar',(ROOT/page).read_text())

    def test_direct_tutorials(self):
        software=(ROOT/'software.html').read_text()
        projects=json.loads((ROOT/'content/software.json').read_text())
        readers={'SAGUI':'sagui','CAPIVARA':'capivara','spectropath':'spectropath',
            'SCONCE-SCMS':'sconce','RadialPaths':'radialpaths'}
        for key in ('published','systems'):
            for item in projects[key]:
                name=item['name']
                record=software.split('id="'+slugify(name)+'"',1)[1].split('</article>',1)[0]
                url='href="'+html.escape(item['getting_started_url'])+'"'
                self.assertIn(url,record,name)
                if name in readers:
                    for page in (readers[name]+'.html','index.html'):
                        self.assertIn(url,(ROOT/page).read_text(),name)

    def test_release_policy(self):
        for name in public_files():
            if name.endswith(('.html','.json','.js','.bib')):
                text=(ROOT/name).read_text().lower()
                for word in ['#ongoing','work in progress','unpublished manuscript','in preparation','in development','under review']:
                    self.assertNotIn(word,text,msg=f'{name} contains {word}')
        for page in ('index','programme','research','contributions','software','radialpaths','spectropath','line-profiles'):
            self.assertIn('arXiv preprint',(ROOT/(page+'.html')).read_text())
        catalogue=(ROOT/'publications.html').read_text()
        for work in json.loads((ROOT/'content/publications.json').read_text()):
            if 'preprint' in work['facets']:
                record=catalogue.split('data-id="'+work['id']+'"',1)[1].split('</article>',1)[0]
                self.assertIn('arXiv preprint',record)
                self.assertTrue(any('arxiv.org/abs/' in item['url'] for item in work['links']))

