"""Rebuild the SCONCE reader from the paper's public replication directory.

python scripts/prepare_sconce.py /path/to/Data_Outputs/Illustris_Data
Needs NumPy, SciPy, Astropy. Source tree, including the Illustris notebook:
https://github.com/zhangyk8/sconce-scms/tree/8c721bbf3e1274b186357e5ca47380a81adfffac/examples/Theory_Method_Code
Use the extracted Figure 5 from arXiv 2207.07001 page 10 alongside these data.
"""
import hashlib
import pickletools
from pathlib import Path
import sys
import numpy as np
from astropy.cosmology import WMAP9
from scipy.spatial import cKDTree

FILES = {
    'halo': ('Illustris_z0_new.csv', 'c8a5585abb956c8613c8d51c9c71e629975c02b2'),
    'mock': ('Illustris_DirLinSCMS_z0_0.5h_40b.dat', '06874d36efe867f210a5c4a3610bf83a2249cb65'),
    'real': ('Illustris_DirLinSCMS_z0_0.5h_40b_true.dat', '0c0f099db1aa4b47c02f10d897d10ababcf68f97'),
    'dist': ('dist_diff_DirLinSCMS_obs_cos_z0_0.5h_40b_comov.dat', '457a08754948dcec5e2f1524261c0fb97710b137'),
    'eu': ('Illustris_EuSCMS_z0_1.5h.dat', '2c8b0d8edbffbb111e13c3de0a482696847db9e7'),
    'eutrue': ('Illustris_EuSCMS_z0_1.5h_true.dat', '2a5c634c47c2511ca06edddbb6d72274f062eecf'),
    'eudist': ('dist_diff_EuSCMS_obs_cos_z0_1.5h_comov.dat', '266358fca8e8f4a53735662c35be9c0aa49528cf'),
    'disp': ('dist_diff_Disperse_obs_cos_z0_s9_comov.dat', '0624ada889e5c81e6dc1003b5d2e2ed131d57f08'),
}
ROOT = Path(__file__).resolve().parents[1]/'assets'/'sconce'


def source(directory, key):
    name, sha = FILES[key]
    b = (directory/name).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() == sha
    return b


def arrays(directory, key):
    # Only read literal byte strings from the pinned NumPy files. No unpickling.
    return [np.frombuffer(val, dtype='<f8') for op,val,_ in
            pickletools.genops(source(directory,key)) if op.name=='BINBYTES']


def encode(positions):
    # Component resolution 0.00125 Mpc/h. Do not round before nearest-neighbour search.
    u = np.rint((positions+2)*800)
    assert u.min()>=0 and u.max()<=65535
    return u.astype('<u2').tobytes()


def build(directory):
    ROOT.mkdir(exist_ok=True)
    from io import BytesIO
    cat=np.loadtxt(BytesIO(source(directory,'halo')),skiprows=1,delimiter=',',usecols=(11,12,13,14))
    assert cat.shape==(131727,4)
    ra,dec=np.deg2rad(cat[:,:2]).T
    # Interpolate on a dense grid. Both directed distances below are checked against
    # the authors' independently archived values before the browser files are written.
    grid=np.linspace(-.01,.05,30001)
    chi=WMAP9.h*WMAP9.comoving_distance(grid).value

    def distance(z):
        assert grid[0]<=z.min() and z.max()<=grid[-1]
        return np.interp(z,grid,chi)

    halo=distance(cat[:,3])[:,None]*np.stack([np.cos(ra)*np.cos(dec),
        np.sin(ra)*np.cos(dec),np.sin(dec)],axis=1)
    (ROOT/'haloes.bin').write_bytes(encode(halo))

    def positions(key, redshift):
        conic=key in ('mock','real')
        entries,=arrays(directory,key)
        a=entries.reshape(-1,5 if conic else 3)
        if conic:
            z=cat[:,redshift]
            a=a[(a[:,4]==1)&(a[:,3]>z.min())&(a[:,3]<z.max())]
            a=a[:,:3]/np.linalg.norm(a[:,:3],axis=1,keepdims=True)*a[:,3,None]
        # Figure 5 notebook uses component-wise WMAP9 for BOTH sets of ridge samples.
        return distance(a)

    for name,observed,truth,ref in [('sconce','mock','real','dist'),('standard','eu','eutrue','eudist')]:
        obs=positions(observed,2)
        cos=positions(truth,3)
        errors,reverse=arrays(directory,ref)
        d,indices=cKDTree(cos).query(obs)
        for actual,wanted in [(d,errors),(cKDTree(obs).query(cos)[0],reverse)]:
            assert actual.shape==wanted.shape and np.max(abs(actual-wanted))<1.e-6
        print(name, len(obs),len(cos),np.median(errors),max(abs(d-errors)))
        header=np.array([len(obs),len(cos)],dtype='<u4').tobytes()
        (ROOT/(name+'.bin')).write_bytes(header+encode(obs)+encode(cos)+
            indices.astype('<u4').tobytes()+errors.astype('<f4').tobytes())
    disp=arrays(directory,'disp')[0]
    assert len(disp)==4455
    (ROOT/'disperse.bin').write_bytes(disp.astype('<f4').tobytes())


if __name__=='__main__':
    build(Path(sys.argv[1]))

