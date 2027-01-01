"""Verify a checked, typeset CV. No separate PDF is written from website data."""
import hashlib
import json
from pathlib import Path
from html import escape
import argparse
import shutil

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets/cv"

def verify(directory):
    meta = json.loads((directory/'cv.json').read_text())
    if meta['schema'] != 1 or not 5 <= meta['pages'] <= 80 or not meta['sections']:
        raise ValueError("Expected the full CV")
    pdf = (directory/'cv.pdf').read_bytes()
    if not pdf.startswith(b'%PDF-') or hashlib.sha256(pdf).hexdigest() != meta['sha256']:
        raise ValueError("The CV and reader index do not match")
    for n in range(1,meta['pages']+1):
        with (directory/f'page-{n}.png').open('rb') as fh:
            if fh.read(8) != b'\x89PNG\r\n\x1a\n':
                raise ValueError("Missing rendered CV page")
    if not all(0 < section['page'] <= meta['pages'] for section in meta['sections']):
        raise ValueError("Broken section link")
    return meta

def render():
    record = verify(DEST)
    n = record["pages"]
    sections = ''.join(f'<a href="assets/cv/cv.pdf#page={s["page"]}" data-sheet="{s["page"]}">{escape(s["label"])}<span>{s["page"]:02}</span></a>' for s in record["sections"])
    return f'''<div class="cv-layout" data-pages="{n}">
<section class="cv-guide">
<header class="fr-opening"><p class="kicker">Rafael S. de Souza</p><h1>Curriculum vitae</h1>
<p id="cv-edition">{escape(record["edition"])} · {n} pages</p></header>
<div class="cv-tools"><a id="cv-open" href="assets/cv/cv.pdf">Open full PDF</a><a id="cv-save" href="assets/cv/cv.pdf" download="Rafael_de_Souza_Full_CV.pdf">Download PDF</a></div>
<nav id="cv-sections" aria-label="CV sections">{sections}</nav>
<p class="cv-related"><a href="publications.html">Search publications</a> · <a href="about.html">Biography</a></p>
</section>
<section aria-label="Page viewer" id="cv-view">
<div id="cv-controls" hidden><button id="cv-prev" type="button" aria-label="Previous page">←</button>
<output id="cv-page" aria-live="polite">Page 1 of {n}</output>
<button id="cv-next" type="button" aria-label="Next page">→</button></div>
<a id="cv-sheet" href="assets/cv/cv.pdf#page=1"><img src="assets/cv/page-1.png" width="1309" height="1850" alt="Open page 1 of the full academic CV in PDF"></a>
</section></div>'''

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-bundle', type=Path, help='Approved CV Pages artifact directory')
    src = parser.parse_args().from_bundle
    if src:
        meta = verify(src)
        for name in ['cv.pdf','cv.json']+[f'page-{n}.png' for n in range(1,meta['pages']+1)]:
            shutil.copyfile(src/name, DEST/name)
        for f in DEST.glob('page-*.png'):
            if f.stem[5:].isdigit() and int(f.stem[5:]) > meta['pages']:
                f.unlink()
    print("Full CV verified:",verify(DEST)['edition'])

