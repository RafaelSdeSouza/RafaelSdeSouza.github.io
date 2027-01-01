"""Scientific figures and source links in the Research Programme."""
import html
import json
import math
import re
import unittest
from xml.etree import ElementTree

from public_site import ROOT, public_files


class ProgrammeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / 'programme.html').read_text()
        cls.content = json.loads((ROOT / 'content/programme.json').read_text())
        cls.topics = {t['id']: t for g in cls.content['groups'] for t in g['sections']}
        cls.data = json.loads((ROOT / 'assets/paths/gzmerger29.json').read_text())

    def test_rendered_medians_and_contours(self):
        for key in ('D', 'X'):
            stem = ROOT / 'assets/programme'
            svg = ElementTree.parse(stem / f'gds4608-plot-{key}.svg')
            points = [re.fullmatch(r'translate\(([^,]+),([^)]+)\)', p.get('transform'))
                      for p in svg.findall('.//{*}path') if p.get('transform')]
            self.assertEqual(len(points), 60)
            for k, series in enumerate(self.data[key]['median']):
                for i, y in enumerate(series):
                    point = points[30*k+i]
                    self.assertAlmostEqual(float(point[1]), 45 + 326*(i+.5)/30, delta=.006)
                    self.assertAlmostEqual(float(point[2]), 9-102*math.log10(y)/4, delta=.006)
            contours = ElementTree.parse(stem / f'gds4608-{key}.svg').findall('.//{*}path')
            self.assertEqual(len(contours), 18)
            self.assertTrue(all(len(p.get('d')) > 100 for p in contours))
            self.assertEqual(self.html.count(f'data-coordinate="{key}"'), 2)
        self.assertEqual(self.data['centres'], [[221,72],[133,129]])
        self.assertIn('cx="221.5" cy="194.5"', self.html)
        self.assertIn('field=gzmerger29&amp;rho=D', self.html)

    def test_plotted_thermonuclear_rates(self):
        table = self.topics['nuclear']['table']
        self.assertEqual(len(table['rows']),20)
        self.assertEqual(table['rows'][17],[.8,264.2,1.022])
        self.assertIn(table['from'],self.html)
        shown = re.findall(r'data-temp="([^"]+)" data-rate="([^"]+)" data-factor="([^"]+)"',self.html)
        self.assertEqual([list(map(float,row)) for row in shown],table['rows'])

    def test_sources_and_tutorials(self):
        files = public_files()
        for item in self.topics.values():
            for fig in item.get('figures',[]):
                self.assertIn(fig['src'], files)
                self.assertIn(html.escape(fig['source']), self.html)
                self.assertTrue(item['examples'][fig['reference']] in item['records'])
            for destination in item['links']:
                self.assertIn('href="'+html.escape(destination['url'])+'"',self.html)
        for key in ('CAPIVARA','SAGUI','spectropath','RadialPaths','SCONCE'):
            self.assertIn('>'+key+' tutorial</a>',self.html)
        self.assertLess(self.html.index('id="gds4608"'), self.html.index('id="directory"'))
        self.assertGreater(self.html.index('id="depth"'), self.html.index('id="galaxies"'))

