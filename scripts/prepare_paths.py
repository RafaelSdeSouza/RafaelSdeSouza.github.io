"""Regenerate the two JADES examples from the public RadialPaths data.
python scripts/prepare_paths.py tests/data/jades_preprocessing_reference.npz
Requires numpy and radialpaths at 307719bce67f74a58109aadd0fe6d20da016356d.
MaNGA is reproduced directly from Figure 8. No additional fits are needed.
"""
from pathlib import Path
import json, hashlib, sys
import numpy as np
from radialpaths.reproduction import build_paper_geometry
from radialpaths.profiles import radial_profile


OUT = Path(__file__).resolve().parents[1]/'assets'/'paths'
OUT.mkdir(parents=True,exist_ok=True)
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def numbers(a, precision=9):
    a=np.asarray(a)
    if a.ndim>1:
        return [numbers(r,precision) for r in a]
    if a.dtype.kind in 'ui':
        return a.tolist()
    return [float(f'{x:.{precision}g}') if np.isfinite(x) else None for x in a]


def write(tag, data):
    out=OUT/(tag+'.json')
    out.write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n')
    print(tag, out.stat().st_size, flush=True)


def jades(src):
    assert sha(src)=='92f06154b2257046a7f104fb5f85144560f1b7d6f506c2fc2f21fc016c526f2d'
    a=np.load(src,allow_pickle=False)
    for tag in ['gzmerger09','gzmerger29']:
        f=lambda prop:a[tag+'_'+prop]
        m=f('final_support')
        img=f('image')-f('background')
        img=img/img[m].max()
        g=build_paper_geometry(m,f('selected_centres'))
        data=dict(size=m.shape[0],centres=f('selected_centres')[:,::-1].tolist(),
                  image=numbers(img.ravel()),position=np.flatnonzero(m).tolist(),
                  label=g.labels[m].tolist(),d=numbers(g.centre_distance[m]),
                  b=numbers(g.boundary_distance[m]),extent=numbers(g.extents))
        assert m.shape==(267,267) and np.isfinite(img).all()
        for key in ('D','X'):
            rho=g.coordinate('rho_'+key)[m]
            p=radial_profile(img,g,coordinate='rho_'+key,bins=30,min_pixels=6)
            bins=np.minimum(29,np.searchsorted(np.linspace(0,1,31).astype(rho.dtype),rho,side='right')-1)
            for j in [0,1]:
                assert np.array_equal(np.bincount(bins[g.labels[m]==j],minlength=30),p.count[j])
            data[key]=dict(bins=bins.tolist(),rho=numbers(rho),
                **{k:numbers(getattr(p,k)) for k in ('count','median','p16','p84')})
        write(tag,data)


if __name__=='__main__':
    jades(sys.argv[1])
