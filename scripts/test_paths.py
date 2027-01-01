"""Check the numerical values that reach the browser, without external data packages."""
import json
from statistics import median
import unittest
from public_site import ROOT, public_files


def data(name):
    return json.loads((ROOT/'assets/paths'/(name+'.json')).read_text())


class PathsTest(unittest.TestCase):
    def test_release(self):
        files=public_files()
        for page in ('radialpaths.html','spectropath.html','line-profiles.html'):
            self.assertIn(page,files)
            for source in ('index.html','programme.html','research.html'):
                self.assertIn('href="'+page+'"',(ROOT/source).read_text())
        self.assertIn('href="spectropath.html"',(ROOT/'line-profiles.html').read_text())
        self.assertIn('href="line-profiles.html"',(ROOT/'spectropath.html').read_text())
        for path in files:
            if path.endswith(('.html','.js','.json','.svg','.txt','.css')):
                self.assertNotIn('vorbin',(ROOT/path).read_text().lower(),msg=path)

    def test_radial(self):
        for tag,n in [('gzmerger09',11298),('gzmerger29',50163)]:
            a=data(tag)
            self.assertEqual(len(set(a['position'])),n)
            self.assertEqual(len(a['image']),267**2)
            self.assertEqual(max(a['image'][j] for j in a['position']),1)
            for k,(x,y) in enumerate(a['centres']):
                i=a['position'].index(y*267+x)
                self.assertEqual(a['label'][i],k)
                self.assertEqual(a['d'][i],0)
            for key in ['D','X']:
                p=a[key]
                bins=[[[] for _ in range(30)] for _ in range(2)]
                for i,pos in enumerate(a['position']):
                    k=a['label'][i]
                    r=a['d'][i]/(a['d'][i]+a['b'][i] if key=='D' else a['extent'][k])
                    self.assertAlmostEqual(r,p['rho'][i],delta=2e-7)
                    b=p['bins'][i]
                    self.assertLessEqual(abs((b+.5)-r*30),.50001)
                    bins[k][b].append(a['image'][pos])
                for k,group in enumerate(bins):
                    for b,values in enumerate(group):
                        self.assertEqual(len(values),p['count'][k][b])
                        if len(values)<6:
                            self.assertIsNone(p['median'][k][b])
                            continue
                        self.assertAlmostEqual(median(values),p['median'][k][b],delta=2e-8)
                        self.assertLessEqual(p['p16'][k][b],p['median'][k][b])
                        self.assertGreaterEqual(p['p84'][k][b],p['median'][k][b])

    def test_manga_public_figure(self):
        import hashlib
        files=public_files()
        figure="assets/paths/manga-figure-8.png"
        self.assertIn(figure,files)
        raw=(ROOT/figure).read_bytes()
        git_blob=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        self.assertEqual(git_blob,"3a6546185cb8dee9c2044b6ea10ab6cf8a6f8cd4")
        self.assertEqual({s for s in files if s.startswith("assets/paths/")},
            {figure, "assets/paths/gzmerger09.json", "assets/paths/gzmerger29.json"})
        html=(ROOT/"spectropath.html").read_text()
        for plate in ("7443-12703","8135-12701","8443-6102","10224-6104","11749-12701"):
            self.assertIn(plate,html)
        self.assertIn("arXiv preprint",html)
        self.assertIn("Figure 8",html)
