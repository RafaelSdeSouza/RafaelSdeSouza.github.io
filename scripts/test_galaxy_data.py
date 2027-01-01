"""Regression checks for figures, masks, regional integrity and real data anchors."""
import json
import math
import unittest
from collections import Counter
from public_site import ROOT, public_files

data=ROOT/'assets/galaxies'
def read(key):
    return json.loads((data/(key+'.json')).read_text())

class GalaxyData(unittest.TestCase):
    def test_tiles(self):
        for name, n, nr in [('sagui',8,20), ('capivara',15,8)]:
            group=read(name)['fields']
            self.assertEqual(len(set(f['key'] for f in group)),n)
            for f in group:
                counts=Counter()
                for row in f['rows']:
                    end=0
                    self.assertEqual(len(row)%3,0)
                    for x,size,label in zip(row[0::3],row[1::3],row[2::3]):
                        self.assertGreaterEqual(x,end)
                        self.assertGreater(size,0)
                        end=x+size
                        self.assertLessEqual(end,f['width'])
                        counts[label]+=size
                self.assertEqual(set(counts),set(range(1,nr+1)))
                self.assertEqual(counts,{r['id']:r['count'] for r in f['regions']})

    def test_photometry(self):
        s=read('sagui')
        models=[]
        n=0
        for f in s['fields']:
            self.assertEqual(len(f['bands']),len(f['wave']))
            self.assertEqual(sorted(f['wave']),f['wave'])
            for r in f['regions']:
                n+=len(r['flux'])
                self.assertEqual(len(r['flux']),len(f['bands']))
                self.assertEqual(len(r['err']),len(f['bands']))
                self.assertTrue(all(math.isfinite(v) for v in r['flux']))
                self.assertTrue(all(v>0 for v in r['err']))
                if 'model' in r:
                    models.append((f['key'],r['id']))
                    self.assertEqual(len(r['model']),14)
                    self.assertAlmostEqual(r['flux'][5],5.52385210513559)
                    self.assertAlmostEqual((r['flux'][-1]-r['model'][-1])/r['fitError'][-1],-4.371623696012379)
        self.assertEqual(n,1860)
        self.assertEqual(models,[('8',8)])
        self.assertEqual([(q['target'],q['n']) for q in s['targets']],[(5,20),(10,10),(15,4),(20,2)])

    def test_spectra(self):
        valid=0
        for field in read('capivara')['fields']:
            obj=read(field['key'])
            self.assertEqual(obj['key'],field['key'])
            self.assertEqual(len(obj['series']),8)
            for meta,row in zip(field['regions'],obj['series']):
                self.assertEqual(meta['id'],row['id'])
                self.assertEqual(len(row['flux']),2201)
                self.assertEqual(len(row['err']),2201)
                self.assertTrue(all((f is None)==(e is None) for f,e in zip(row['flux'],row['err'])))
                self.assertEqual(2201-row['flux'].count(None),meta['complete'])
                valid+=meta['complete']
            if field['key']=='8932-3701':
                self.assertEqual([r['complete'] for r in field['regions'][:2]],[1739,1518])
                self.assertAlmostEqual(obj['series'][4]['flux'][6732-4800],529.1799650192261)
        self.assertEqual(valid,244877)

    def test_links(self):
        for name in ('sagui','capivara'):
            for page in ('index','research','software','programme','contributions'):
                self.assertIn('href="'+name+'.html"',(ROOT/(page+'.html')).read_text())
            self.assertNotIn('id="compare"',(ROOT/(name+'.html')).read_text())
        inventory=public_files()
        self.assertIn('assets/galaxies/8932-3701.json',inventory)
        self.assertNotIn('scripts/galaxy_sources.json',inventory)
