"""Verify the data the browser actually receives, including all nearest-point references."""
import math
from statistics import median
import struct
import unittest

from public_site import ROOT, public_files

ASSETS = ROOT/'assets'/'sconce'


class TestSconce(unittest.TestCase):
    def test_volume(self):
        xyz=(ASSETS/'haloes.bin').read_bytes()
        self.assertEqual(len(xyz),131727*6)
        for row in struct.iter_unpack('<3H',xyz):
            self.assertTrue(all(0.0 <= u/800-2 < 75.1 for u in row))
        control=[v for v, in struct.iter_unpack('<f',(ASSETS/'disperse.bin').read_bytes())]
        self.assertEqual(len(control),4455)
        self.assertAlmostEqual(median(control),1.706973,places=5)

    def test_coordinates_and_offsets(self):
        for name,n,m,expected,within in [('sconce',103274,103275,.32536216,.88607007),
                                         ('standard',103275,103274,.70748012,.67167272)]:
            data=(ASSETS/(name+'.bin')).read_bytes()
            self.assertEqual((n,m),struct.unpack_from('<2I',data))
            k=8+6*(n+m)
            self.assertEqual(len(data),k+8*n)
            ids=struct.unpack_from('<%dI'%n,data,k)
            distances=struct.unpack_from('<%df'%n,data,k+n*4)
            self.assertAlmostEqual(median(distances),expected,places=6)
            self.assertAlmostEqual(sum(d<=1 for d in distances)/n,within,places=6)
            for i,j in enumerate(ids):
                self.assertLess(j,m)
                a=struct.unpack_from('<3H',data,8+6*i)
                b=struct.unpack_from('<3H',data,8+6*(n+j))
                # Each endpoint moves at most half a coordinate increment per axis.
                self.assertAlmostEqual(math.dist(a,b)/800,distances[i],delta=.00217)

    def test_navigation(self):
        files=public_files()
        for file in ASSETS.iterdir():
            self.assertIn(file.relative_to(ROOT).as_posix(),files)
        for f in ['index','research','programme','software']:
            self.assertIn('href="sconce.html"', (ROOT/(f+'.html')).read_text())
        text=(ROOT/'sconce.html').read_text()
        self.assertNotIn('id="depth"',text)
        self.assertIn('id="slab-centre"',text)
        for f in ['sconce.html','sconce.css','sconce.js','assets/vendor/d3.v5.9.2.min.js']:
            self.assertIn(f,files)

