"""Package the published COIN tables and CAPIVARA Atlas exports without rerunning a fit.
Pass a directory containing the three versioned checkouts named by repository, or
a cache with the local names in galaxy_sources.json. Requires only Python 3.
"""
from pathlib import Path
import csv
import json
import hashlib
import math
import struct
import sys
from itertools import groupby

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'assets/galaxies'
MANIFEST = json.loads((HERE/'galaxy_sources.json').read_text())

def inputs(folder):
    cached = {}
    for repo in MANIFEST:
        for f in repo['files']:
            p = folder / repo['repo'].split('/')[-1] / f['path']
            if not p.exists():
                p = folder / f['local']
            raw = p.read_bytes()
            digest = hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
            if digest != f['blob']:
                raise ValueError(f"Wrong source version for {p}")
            cached[f['local']] = p
    return cached

def read_labels(p):
    raw = p.read_bytes()
    header = {}
    for i in range(0,len(raw),80):
        card = raw[i:i+80].decode('ascii')
        if card[:8].strip() == 'END':
            offset = (i+80+2879)//2880*2880
            break
        header[card[:8].strip()] = card[10:30].strip()
    assert header['NAXIS']=='2' and header['BITPIX']=='32'
    assert 'BSCALE' not in header and 'BZERO' not in header
    w, h = int(header['NAXIS1']), int(header['NAXIS2'])
    return [list(struct.unpack_from('>'+str(w)+'i',raw,offset+4*w*i)) for i in range(h)]

def make_map(labels,regions):
    # Origin lower left in FITS and Atlas. Store top row first for SVG.
    width=len(labels[0])
    assert all(len(row)==width for row in labels)
    rows=[[i or 0 for i in row] for row in labels[::-1]]
    assert set(k for row in rows for k in row)==set(range(len(regions)+1))
    for region in regions:
        assert sum(row.count(region['id']) for row in rows)==region['count']
    spans=[]
    for row in rows:
        x=0
        runs=[]
        for k,g in groupby(row):
            n=len(list(g))
            if k: runs.extend([x,n,k])
            x+=n
        spans.append(runs)
    return {'width':width,'rows':spans}

def readcsv(p):
    with p.open() as f: return list(csv.DictReader(f))

def save(name,data):
    (OUT/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')

def prepare_sagui(files):
    fit=readcsv(files['sagui/bagpipes.csv'])
    band={r['band']:float(r['wave_um']) for r in fit}
    skies=[]
    for key in ['8','10','11','1_2_3','4','5_6','7','9']:
        tag='sagui'+key
        rows=readcsv(files[f'sagui/SED_flux_wide_{tag}_mad_sky.csv'])
        bands=[b for b in band if b in rows[0]]
        assert set(bands)=={b for b in rows[0] if b.startswith('F') and '_' not in b}
        assert len(rows)==20 and list(range(1,21))==[int(r['region']) for r in rows]
        regions=[]
        for row in rows:
            assert all(row[b+'_n_eff']==row['n_pix'] for b in bands)
            regions.append(dict(id=int(row['region']),count=int(row['n_pix']),
              flux=[float(row[b])*1e6 for b in bands],
              err=[float(row[b+'_err'])*1e6 for b in bands]))
        if key=='8':
            for j,f in enumerate(fit):
                assert math.isclose(regions[7]['flux'][j],float(f['obs_ujy']),rel_tol=1e-12)
                assert math.isclose(float(f['pull']),(float(f['obs_ujy'])-float(f['model_ujy']))/float(f['err_ujy']),abs_tol=1e-12)
            regions[7]['fitError']=[float(f['err_ujy']) for f in fit]
            regions[7]['model']=[float(f['model_ujy']) for f in fit]
        geom=make_map(read_labels(files['sagui/'+tag+'.fits']),regions)
        skies.append(dict(key=key,bands=bands,wave=[band[b] for b in bands],regions=regions,**geom))
    targets=[]
    for row in readcsv(files['sagui/snr_selection.csv']):
        t=int(row['target_min_snr'])
        options=readcsv(files['sagui/snr_candidates.csv'])
        best=max([c for c in options if float(c['min_snr'])>=t],key=lambda r:int(r['Ncomp']))
        assert row['selected_Ncomp']==best['Ncomp']
        assert row['achieved_min_snr']==best['min_snr']
        assert row['achieved_median_snr']==best['median_snr']
        targets.append(dict(target=t,n=int(best['Ncomp']),low=float(best['min_snr']),median=float(best['median_snr'])))
        name=f'snr_{t:02}.png'
        (OUT/name).write_bytes(files['sagui/'+name].read_bytes())
    save('sagui',dict(fields=skies,targets=targets))
    print('SAGUI',len(skies),'fields,',sum(len(f['bands'])*len(f['regions']) for f in skies),'fluxes')

def prepare_capivara(files):
    atlas=json.loads(files['capivara/collection.json'].read_text())
    collection=[]
    for entry in atlas['entries']:
        k=entry['object']
        d=json.loads(files['capivara/'+k+'.json'].read_text())
        assert k==d['object'] and d['actual_k']==8 and d['representation']=='full_flux'
        assert d['wavelength']==list(range(4800,7001))
        assert d['wavelength_frame']=='observed' and d['wavelength_medium']=='vacuum'
        assert d['flux_unit']=='1E-17 erg/s/cm^2/Angstrom/spaxel'
        regions=[]
        series=[]
        for r in d['regions']:
            n=r['n_spaxels']
            flux=r['spectrum']
            var=r['variance_spatial']
            assert len(flux)==len(var)==len(r['valid_counts'])==2201
            assert all((f is None)==(v is None)==(c<n) for f,v,c in zip(flux,var,r['valid_counts']))
            assert math.isclose(1-flux.count(None)/2201,r['complete_fraction'])
            regions.append(dict(id=r['region'],count=n,complete=2201-flux.count(None)))
            series.append(dict(id=r['region'],flux=flux,err=[math.sqrt(v) if v is not None else None for v in var]))
        assert sum(r['count'] for r in regions)==entry['n_spaxels']
        assert [r['id'] for r in regions]==list(range(1,9))
        collection.append(dict(key=k,z=d['redshift'],regions=regions,**make_map(d['labels'],regions)))
        save(k,dict(key=k,series=series))
    save('capivara',dict(fields=collection))
    print('CAPIVARA',len(collection),'fields,',sum(r['complete'] for f in collection for r in f['regions']),'valid channels')
if __name__=='__main__':
    source=inputs(Path(sys.argv[1]))
    OUT.mkdir(exist_ok=True,parents=True)
    prepare_sagui(source)
    prepare_capivara(source)
