"""Check gallery links, the actual images served and the scientific inputs."""
import json
import struct
import unittest
from html import escape
from public_site import ROOT, public_files

class GalleryTests(unittest.TestCase):
    def test_gallery_links_and_art(self):
        files = public_files()
        home = (ROOT/'index.html').read_text()
        notes = (ROOT/'gallery.html').read_text()
        self.assertNotIn("The scenes are synthetic", home)
        records=json.loads((ROOT/'content/home.json').read_text())['gallery']
        self.assertEqual(len(records),len(set(row['slug'] for row in records)))
        for row in records:
            key=row['slug']
            self.assertIn('gallery.html#'+key,home)
            self.assertIn('id="'+key+'"',notes)
            for ref in ('url','doi','source'):
                self.assertIn('href="'+escape(row[ref])+'"',notes)
            for suffix,expected in [('',(2256,1410)),('-small',(1120,700))]:
                filename=f'assets/images/observatory/{key}{suffix}.webp'
                self.assertIn(filename,files)
                self.assertIn(filename,home)
                self.assertIn(filename,notes)
                data=(ROOT/filename).read_bytes()
                self.assertEqual(data[8:16],b'WEBPVP8 ')
                self.assertEqual(tuple(x & 16383 for x in struct.unpack_from('<HH',data,26)),expected)
        self.assertFalse(any(f.endswith(('.fits','.blend','GCs_full.csv')) for f in files))
    def test_observed_inputs(self):
        read=lambda path:json.loads((ROOT/'assets'/path).read_text())
        sag=next(x for x in read('galaxies/sagui.json')['fields'] if x['key']=='8')
        self.assertEqual((len(sag['bands']),len(sag['regions']),sum(x['count'] for x in sag['regions'])),(14,20,4965))
        spectra=read('galaxies/11014-3704.json')['series']
        self.assertEqual(len(spectra),8)
        self.assertTrue(all(all(v is not None and v>0 for v in s['flux'][6691-4800:6780-4800]) for s in spectra))
        self.assertEqual(len(read('paths/gzmerger29.json')['position']),50163)
        self.assertEqual(struct.unpack_from('<II',(ROOT/'assets/sconce/sconce.bin').read_bytes()),(103274,103275))
        self.assertEqual((ROOT/'assets/sconce/haloes.bin').stat().st_size,131727*6)

