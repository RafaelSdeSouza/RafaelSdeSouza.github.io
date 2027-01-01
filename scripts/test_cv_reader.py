"""Guard the single-source academic CV edition."""
import unittest
from public_site import public_files, ROOT
from render_cv import verify, DEST
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path


class ReaderChecks(unittest.TestCase):
    def test_self_contained(self):
        record = verify(DEST)
        files = public_files()
        self.assertTrue({'cv.html','cv.js','assets/cv/cv.json','assets/cv/cv.pdf'} <= files)
        self.assertTrue(all(f'assets/cv/page-{p}.png' in files for p in range(1,record['pages']+1)))
        self.assertEqual([s['label'] for s in record['sections']][-1], "Science fiction")
        self.assertFalse(any(f.endswith(('.tex','.aux','.bbl','.blg','.log')) for f in files))
        for filename in ['index.html','about.html','contact.html','leadership.html','software.html','publications.html']:
            html = (ROOT/filename).read_text()
            self.assertIn('href="cv.html"',html)
            self.assertNotIn('href="assets/cv/cv.pdf"',html)
        reader = (ROOT/'cv.html').read_text()
        self.assertNotIn('http-equiv="refresh"',reader)
        self.assertIn('download="Rafael_de_Souza_Full_CV.pdf"',reader)
        for item in record['sections']:
            self.assertIn('href="assets/cv/cv.pdf#page=' + str(item['page']) + '"',reader)
    def test_mismatch(self):
        with TemporaryDirectory() as tmp:
            shutil.copyfile(DEST/'cv.json',Path(tmp)/'cv.json')
            (Path(tmp)/'cv.pdf').write_bytes(b'%PDF-broken')
            with self.assertRaisesRegex(ValueError,'do not match'):
                verify(Path(tmp))
