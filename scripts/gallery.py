"""Reproducible data sculptures for the rotating gallery. Blender 4.3.
Run scripts/make_gallery.sh to fetch inputs pinned by digest and build all views.
Blender meshes and emissive curves use a shared orthographic camera. Tracer
density, lens glow, colours and relief are display choices. See gallery.md.
"""
import json, contourpy
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'assets'
import sys, math, os, bpy, numpy as np
from scipy.ndimage import gaussian_filter as gf, map_coordinates, zoom
from mathutils import Euler,Vector
from math import pi
argv=sys.argv[sys.argv.index('--')+1:]
name,output=argv[:2]
W=int(argv[2]); H=round(W*.625); unit=W/10
rng=np.random.default_rng({'capivara':102,'counts':339,'forest':773,'sagui':827,'spectropath':371,'radialpaths':490,'sconce':607}[name])
N=rng.standard_normal
U=rng.random
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.use_denoising=False
scene.render.film_transparent=True
scene.render.resolution_x=W;scene.render.resolution_y=H;scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
cam=bpy.data.objects.new('Orthographic Camera',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=10;cam.location=(0,0,20);scene.camera=cam
bpy.context.view_layer.update()
X,Y=np.meshgrid((np.arange(W,dtype='f')+.5-W/2)/unit,(np.arange(H,dtype='f')+.5-H/2)/unit)
def gaussian(a,s):
    if s<.38:return a
    k=max(1,int(s/3))
    if k>1:
        a=zoom(a,1/k,order=1)
        a=gf(a,s/k)
        return zoom(a,(H/a.shape[0],W/a.shape[1]),order=1)
    return gf(a,s)
def rot(angles):
    return np.array(Euler(tuple(math.radians(a) for a in angles),'XYZ').to_matrix(),dtype='f')
def photometry(x,y,z,intensity=1.,angles=(0,0,0),offset=(0,0,0),label='Stellar disc'):
    """Flux conserving parallel projection of Blender particle geometry."""
    vertices=np.column_stack([x,y,z]).astype('f')
    mesh=bpy.data.meshes.new(label)
    mesh.vertices.add(len(vertices));mesh.vertices.foreach_set('co',vertices.ravel());mesh.update()
    ob=bpy.data.objects.new(label,mesh);scene.collection.objects.link(ob)
    ob.rotation_euler=tuple(math.radians(a) for a in angles);ob.location=offset
    bpy.context.view_layer.update()
    matrix=np.array(cam.matrix_world.inverted() @ ob.matrix_world,dtype='f')
    coords=np.empty_like(vertices);mesh.vertices.foreach_get('co',coords.ravel())
    u=(coords@matrix[0,:3]+matrix[0,3])*unit+W*.5
    v=(coords@matrix[1,:3]+matrix[1,3])*unit+H*.5
    ok=(u>=0)&(u<W)&(v>=0)&(v<H)
    w=None if np.isscalar(intensity) else intensity[ok]
    a=np.bincount(v[ok].astype('i')*W+u[ok].astype('i'),weights=w,minlength=W*H).reshape(H,W)
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(mesh)
    return a.astype('f')*(float(intensity) if np.isscalar(intensity) else 1.)
def emit(a,rgb):
    for i,c in enumerate(rgb):img[:,:,i]+=a*c
def mist(a,sizes,weights):
    return sum(gaussian(a,unit*s)*w for s,w in zip(sizes,weights))
img=np.zeros((H,W,3),dtype='f')
def starpoints(n,st=1.,maxs=1.):
    # Foreground stars have a faint halo and four diffraction spikes.
    for k in range(2):
        a=np.zeros((H,W),dtype='f')
        xx=rng.integers(W,size=n);yy=rng.integers(H,size=n)
        a[yy,xx]=rng.pareto(1.17,n).clip(.1,maxs*198)*st*(unit/200)**2
        lum=mist(a,[.003,.007,.018,.044],[.4,.4,.8,2.6])
        for i in np.where(a[yy,xx]>22*(unit/200)**2)[0]:
            q=max(4,int(unit*.10));x,y=xx[i],yy[i]
            if q<x<W-q and q<y<H-q:
                axis=np.exp(-abs(np.arange(-q,q+1))/(q*.32))
                power=a[y,x]*.012
                lum[y,x-q:x+q+1]+=axis*power
                lum[y-q:y+q+1,x]+=axis*power
        emit(lum,[(.37,.61,1.),(1,.72,.46)][k])
def curve(points,c,rad):
    lines=bpy.data.curves.new('Constant level','CURVE');lines.dimensions='3D';lines.bevel_depth=rad;lines.bevel_resolution=1
    spl=lines.splines.new('POLY');spl.points.add(len(points)-1)
    pts=np.column_stack([points,np.ones(len(points))]).astype('f');spl.points.foreach_set('co',pts.ravel())
    ob=bpy.data.objects.new('Isoline',lines);scene.collection.objects.link(ob)
    mat=bpy.data.materials.new('Light');mat.use_nodes=True
    node=mat.node_tree.nodes.new('ShaderNodeEmission');node.inputs[0].default_value=(*c,1)
    mat.node_tree.links.new(node.outputs[0],mat.node_tree.nodes['Material Output'].inputs[0])
    lines.materials.append(mat)
def linespass():
    scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA'
    p=output+'.exr';scene.render.filepath=p;bpy.ops.render.render(write_still=True)
    plane=bpy.data.images.load(p);f=np.empty((H,W,4),dtype='f');plane.pixels.foreach_get(f.ravel())
    bpy.data.images.remove(plane);os.unlink(p)
    img[:]+=f[:,:,:3]
def finish():
    # Diffusion and lens bloom, then a soft photographic shoulder.
    for i in range(3):
        a=img[:,:,i].copy()
        img[:,:,i]+=mist(a,[.013,.044,.14,.38],[.16,.17,.17,.16])
    img[:]+=np.array([.0018,.0036,.0068],dtype='f')
    f=img.copy()
    img[:]=np.clip((f*(2.51*f+.03))/(f*(2.43*f+.59)+.14),0,1)
    pixels=np.ones((H,W,4),dtype='f');pixels[:,:,:3]=img
    plate=bpy.data.images.new(name,width=W,height=H,alpha=True,float_buffer=True)
    plate.pixels.foreach_set(pixels.ravel());plate.update()
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    plate.save_render(output,scene=scene)

inputs=Path(argv[3])
blue=(.058,.41,1.15)
aqua=(.04,.86,1.13)
amber=(1.33,.405,.052)
white=(1.,.924,.72)
def load(p):
    return json.loads((base/p).read_text())
def input_file(key,digest):
    import hashlib
    data=(inputs/key).read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest, key
    return data
def paint(p,w,c,title,s=(.003,.012,.057,.22),amps=(.57,.43,.53,.48)):
    a=photometry(*p.T,w,label=title)
    emit(mist(a,s,amps)*(unit/200)**2,c)
def trace(p,n,scale,colour,energy,label,soft=1.):
    # Monte Carlo kernel projection using measured samples as the source points.
    # The new points are light samples, never additional observations.
    a=np.asarray(scale)
    ix=rng.integers(len(p),size=n)
    pos=p[ix]+N((n,3))*rng.lognormal(-3.4,1.08,n)[:,None]*soft
    w=rng.lognormal(-1.69,1.74,n)*energy*(a[ix] if a.ndim else a)
    paint(pos,w,colour,label)
def field_mask(field):
    mask=np.zeros((len(field['rows']),field['width']),int)
    for j,row in enumerate(field['rows']):
        for x,length,k in np.reshape(row,(-1,3)):mask[-1-j,x:x+length]=k
    assert np.array_equal(np.bincount(mask.ravel())[1:],[r['count'] for r in field['regions']])
    return mask
def project(x,y,z,angles,offset):
    return np.column_stack(np.broadcast_arrays(x,y,z)) @ rot(angles).T + offset
def sagui():
    raw=input_file('sagui8.fits','a5d1fb14de437464ce30288b81458d97936f2bc71a71fd3317058d844ce8ab35')
    field=next(r for r in load('galaxies/sagui.json')['fields'] if r['key']=='8')
    mask=field_mask(field)
    cube=np.frombuffer(raw,dtype='>f8',offset=5760,count=14*187*190).reshape((14,190,187))
    assert cube[0].shape==mask.shape and np.count_nonzero(mask)==4965
    assert all(('FILTER%-2d= '%(i+1)+"'"+b).encode() in raw[:5760] for i,b in enumerate(field['bands']))
    cube=cube-np.nanmedian(cube[:,mask==0],axis=1)[:,None,None]
    cube=np.nan_to_num(cube)
    # Short-to-long wavelength contrast, projected into ice and copper.
    A=np.maximum(cube[[0,1,2]].mean(axis=0),0)
    B=np.maximum(cube[[6,8,11]].mean(axis=0),0)
    T=(A+B)/2
    fine=(A-gf(A,2.2))/(gf(A,2.2)+.045)
    bluefrac=np.clip(.46+6.8*(A-.74*B)/(A+B+.026)+fine*.45,.02,.99)
    bluefrac=gf(bluefrac,.53)
    L=np.arcsinh(np.maximum(T-.019,0)*2.7)**1.55
    L*=.12+.88*gf((mask>0)*1.,1.2)
    def P(x,y,z):
        return project(.059*(x-92),.059*(y-91),z,(-46,0,29),(.66,-.04,0))
    z=.11*np.log1p(gf(T,1.25)*8)
    for j,(light,col) in enumerate([(L*bluefrac,(.032,.49,1.61)),(L*(1-bluefrac),(1.22,.26,.029)),(L**2.2,white)]):
        n=[1000000,950000,230000][j]
        ids=rng.choice(L.size,n,p=(light/light.sum()).ravel())
        y,x=np.unravel_index(ids,L.shape)
        std=rng.lognormal(-.60,.73,n)
        pts=P(x+N(n)*std,y+N(n)*std,z[y,x]+.022*N(n))
        w=rng.lognormal(-5.57 if j<2 else -7.82,1.86,n)
        paint(pts,w,col,'SAGUI-8 • '+str(j))
    # The boundaries are the delivered 20-region analysis, in the same coordinates.
    for i in range(1,21):
        for path in contourpy.contour_generator(z=(mask==i)*1.).lines(.5):
            if len(path)<28:continue
            x,y=path.T
            pts=P(x,y,map_coordinates(z,(y,x),order=1))
            curve(pts,(.14,.31,.51) if i<5 else (.51,.29,.13),.0031)
    linespass()
    starpoints(4300,.064,.76)

def radialpaths():
    d=load('paths/gzmerger29.json')
    ix=np.array(d['position']);size=d['size']
    h=np.zeros(size*size);h[ix]=1-np.array(d['D']['rho'])
    assert len(ix)==50163 and np.allclose(h[ix],np.array(d['b'])/(np.array(d['d'])+np.array(d['b'])),atol=1e-6)
    h=h.reshape((size,size));lab=np.array(d['label'])
    f=np.maximum(np.asarray(d['image'])[ix],0)
    def P(x,y,z):
        u,v=x-159,y-121
        a=np.radians(28)
        return project(.026*(u*np.cos(a)-v*np.sin(a)),.026*(v*np.cos(a)+u*np.sin(a)),2.52*z,(-57,0,13),(.31,-.73,0))
    for j,c in [(0,amber),(1,aqua)]:
        ids=ix[lab==j]
        y,x=np.unravel_index(ids,h.shape)
        pts=P(x,y,h[y,x])
        bright=(.25+np.arcsinh(220*f[lab==j])*.42)
        trace(pts,530000,bright,c,.084,'JADES F277W on relative depth',.81)
    for k,lev in enumerate(np.arange(.03,.99,.04)):
        for path in contourpy.contour_generator(z=h).lines(lev):
            if len(path)<4:continue
            pts=P(*path.T,lev)
            curve(pts,(1.48,1.09,.67) if k%3==0 else (.77,.62,.48),.0062 if k%3==0 else .003)
    linespass()
    for i,(x,y) in enumerate(d['centres']):
        p=P(x,y,1.)
        trace(p,9600,1,white,.71,'Measured centre',1.95)
    starpoints(3200,.065,.8)

def capivara():
    # Exactly 89 common, valid channels in the observed vacuum frame.
    key="11014-3704"
    series=load('galaxies/'+key+'.json')['series']
    wave=np.arange(6691,6780)
    F=np.asarray([r['flux'] for r in series],float)[:,wave-4800]
    assert F.shape==(8,89) and np.isfinite(F).all()
    for i,fl in enumerate(F):
        t=i/7
        v=np.log(fl/np.median(fl))
        z=np.arcsinh(1.1*v)*1.55
        x=(wave-6729)*.116
        pts=project(x,(t-.5)*4.32,z,(-52,0,-12),(.38,-1.11,0))
        rgb=np.array(blue)*(1-t)**1.7+np.array(amber)*t**1.64+np.array([.12,.36,.39])*np.sin(t*pi)
        curve(pts,rgb*2.6,.009)
        p=np.linspace(0,len(pts)-1,2200)
        dense=np.column_stack([np.interp(p,np.arange(len(pts)),u) for u in pts.T])
        trace(dense,155000,1,rgb,.098,'Spatial region '+str(i+1),1.5)
        paint(pts,2.8,white,'Observed spectral channels')
    linespass()
    starpoints(1800,.043,.72)



def spectropath():
    # Figure 8, second column, UGC 3907. Use its own printed palette as a
    # colour coordinate only. No numerical velocities are recovered here.
    image=bpy.data.images.load(str(base/'paths/manga-figure-8.png'))
    w,h=image.size
    assert (w,h)==(5152,2790)
    image.colorspace_settings.name='Non-Color'
    buf=np.empty(w*h*4,'f');image.pixels.foreach_get(buf)
    a=buf.reshape(h,w,4)[::-1,:,:3]
    from scipy.spatial import cKDTree
    scale=a[919:1972,4900]
    ok=scale.min(axis=1)<.87
    palette=cKDTree(scale[ok])
    ranks=np.linspace(1,-1,len(scale))[ok]
    for k,(low,height,offset) in enumerate([(928,980,-1.04),(1908,882,1.16)]):
        cut=a[low:low+height:3,990:1936:3]
        dist,idx=palette.query(cut.reshape(-1,3))
        values=ranks[idx].reshape(cut.shape[:2])
        good=(dist.reshape(values.shape)<.055)&(np.min(cut,axis=2)<.9)
        assert good.sum()>9500
        print('Printed map samples and colour range:',good.sum(),values[good].min(),values[good].max())
        def P(x,y,t):
            return project((x-157)*.027,(len(cut)*.5-y)*.027,.56*t,(-66,0,12),(.57,offset,0))
        for j,(sel,c) in enumerate([(values<-.14,blue),(np.abs(values)<=.14,white),(values>.14,amber)]):
            y,x=np.where(good&sel)
            t=values[y,x]
            pts=P(x,y,t)
            trace(pts,len(pts)*12,.45+np.abs(t),c,.077,'Hα velocity colour • '+str(k),.56)
            paint(pts,np.ones(len(pts))*.83,c,'Plate raster',(.005,.02,.055),(.13,.12,.15))
        # Isolines of the colour-coordinate relief, trimmed to its actual support.
        z=np.ma.masked_where(~good,gf(np.where(good,values,0.),1.95)/np.maximum(gf(good*1.,1.95),1e-6))
        maker=contourpy.contour_generator(z=z)
        for lev in np.linspace(-.95,.95,17):
            for path in maker.lines(lev):
                if len(path)<25: continue
                curve(P(*path.T,lev),(.27,.46,.8) if lev<0 else (.87,.49,.17),.0037)
    bpy.data.images.remove(image)
    linespass()
    starpoints(2500,.047,.50)

def sconce():
    halo=np.fromfile(base/'sconce/haloes.bin',dtype='<u2').reshape(-1,3)/800.-2.
    raw=(base/'sconce/sconce.bin').read_bytes()
    nm,nt=np.frombuffer(raw,dtype='<u4',count=2)
    ridge=np.frombuffer(raw,dtype='<u2',count=int(3*nm),offset=8).reshape(-1,3)/800.-2.
    truth=np.frombuffer(raw,dtype='<u2',count=int(3*nt),offset=int(8+6*nm)).reshape(-1,3)/800.-2.
    assert len(halo)==131727 and nm==103274 and nt==103275
    def volume(p):
        return (p-[38.79375,21.96625,48.165]) @ rot((-23,19,29)).T*.170+[.49,-.12,0.]
    r=volume(truth);p=volume(halo);q=volume(ridge)
    def weight(v):return .007+.993*np.exp(-.5*((v[:,2]-.2)/1.29)**2)
    trace(r,2100000,weight(r),(.068,.53,1.18),.14,'SCONCE • cosmological redshift ridges',1.41)
    trace(q,1600000,weight(q),amber,.139,'SCONCE • mock redshift ridges',1.38)
    trace(p,960000,weight(p),(.45,.43,.58),.10,'Illustris • halo clouds',1.24)
    paint(p,(.011+weight(p))*rng.lognormal(-.32,1.46,len(p)),(1.,.68,.42),'Illustris • halo locations')
    paint(r,weight(r)*.82,(.42,.74,1.),'SCONCE • ridge samples')
    paint(q,weight(q)*.79,(1.,.53,.17),'Mock • ridge samples')
    starpoints(1200,.035,.46)

def counts():
    # Same elliptical-galaxy cut and V-band transformation as the public tutorial.
    rows=input_file('GCs_full.csv','2207ce6a2d04b34ad64f4cdd162bafc0fbe9da90c7ffed8bf38da2870fc1d8dc').decode().splitlines()
    ell=[r.split() for r in rows[1:] if r.strip() and r.split()[1]=='E']
    data=np.array([[float(r[k]) for k in [2,3,8,9,10]] for r in ell if r[9]!='NA'])
    assert len(ell)==247 and data.shape==(246,5) and np.isfinite(data).all()
    n,err,av,mv,dm=data.T
    mass=-.4*(mv-av-4.83)-.778+1.305*.96
    dx=np.hypot(.4*dm,1.305*.05)
    f=lambda a: np.arcsinh(np.maximum(a,0)/5/np.log(10))
    x=(mass-10.04)*1.71
    y=(f(n)-3.75)*.74
    def P(xx,yy,zz):return project(xx,yy,zz,(-50,0,-4),(-.04,-.63,0.))
    points=P(x,y,1.40)
    # Density relief is an explicit display kernel, not a regression estimate.
    xx,yy=np.meshgrid(np.linspace(-6,5,320),np.linspace(-4,4.2,240))
    field=np.zeros_like(xx)
    for xx0,yy0 in zip(x,y):
        field+=np.exp(-.5*(((xx-xx0)/.31)**2+((yy-yy0)/.26)**2))
    z=np.log1p(field*.62)*.84
    lines=contourpy.contour_generator(x=xx,y=yy,z=z)
    for i,level in enumerate(np.linspace(.08,z.max()-.01,24)):
        t=level/z.max()
        rgb=(.05+t**3,.37+.05*t,1.-.96*t)
        for segment in lines.lines(level):
            if len(segment)>5:
                curve(P(*segment.T,level),np.array(rgb)*1.03,.0054 if i%4==0 else .0032)
    for j,c in enumerate([blue,amber]):
        ix=rng.integers(0,len(x),780000)
        xp=x[ix]+N(len(ix))*.31
        yp=y[ix]+N(len(ix))*.26
        zp=map_coordinates(z,[(yp+4)*239/8.2,(xp+6)*319/11],order=1)
        pts=P(xp,yp,zp)
        weight=np.clip(zp/z.max(),0,1)**2
        trace(pts,len(ix),weight if j else 1-weight,c,.078,'Catalogue density',1.34)
    paint(points,22,white,'Elliptical galaxies')
    for i in range(len(n)):
        left=(mass[i]-dx[i]-10.04)*1.71;right=(mass[i]+dx[i]-10.04)*1.71
        lo,hi=(f(n[i]+np.array([-1,1])*err[i])-3.75)*.74
        curve(P([left,right],y[i],1.40),(.52,.83,1.14),.0032)
        curve(P(x[i],[lo,hi],1.40),(1.,.55,.17),.0034)
    linespass()
    starpoints(2400,.064,.57)



def forest():
    # Sample sizes of M2nat and M2rob in Sitzia et al. (2025), section 3.2.2.
    # A leaf stands for a row in a model. Positions are an artistic layout.
    samples=[672,1377]
    wood=[];lum=[]
    def branch(p,d,r):
        u=p+d
        t=np.linspace(0.,1.,max(10,int(460*np.linalg.norm(d))))
        wave=np.column_stack([np.sin(t*pi),np.sin(t*2*pi),np.sin(t*pi)])
        stem=p+t[:,None]*d+wave*(N(3)*np.linalg.norm(d)*.056)
        for j in range(max(1,round(210*r))):
            wood.append(stem+N(stem.shape)*r*(1-.65*t[:,None]))
            lum.append((.045+r*4.)*(1.30-.62*t)*rng.lognormal(-1.15,.71,len(t)))
        return u
    def limbs(p,d,level,r,count,leaves):
        new=branch(p,d,r)
        if count<=1:
            leaves.append(new)
            return
        n=min(count,3 if level%3 else 4)
        ns=np.full(n,count//n);ns[:count%n]+=1
        a=np.arctan2(d[1],d[0])
        length=np.linalg.norm(d)
        for j,cnt in enumerate(ns):
            ang=a+2*pi*j/n+.39*N()
            b=np.array([1.36*np.cos(ang),np.sin(ang),.31+.49*N()])
            b=(b+.83*d/length) if j else (d/length+.41*b)
            limbs(new,b/np.linalg.norm(b)*length*(.76+.061*N()),level-1,r*.65,cnt,leaves)
    base_p=np.array([.41,.13,-2.14])
    trunk=branch(base_p,np.array([.10,-.12,1.12]),.05)
    for j,(cnt,rgb) in enumerate(zip(samples,[(.055,.68,.83),(1.34,.52,.05)])):
        tips=[]
        limb=np.array([-.74,.05,.46]) if j==0 else np.array([.39,.03,.85])
        limbs(trunk,limb,6,.028,cnt,tips)
        assert len(tips)==cnt
        p=np.array(tips) @ rot((-80,0,0)).T
        paint(p,rng.lognormal(1.72,.56,cnt),rgb,'Municipality model • '+str(cnt))
        trace(p,215*len(p),1,rgb,.052,'Leaf halos',2.47)
    p=np.concatenate(wood) @ rot((-80,0,0)).T
    paint(p,np.concatenate(lum),(1.08,.49,.17),'Branch skeleton',(.003,.016,.075),(.79,.44,.41))
    # Branching roots, for visual balance only.
    for i in range(26):
        x=np.linspace(0,1,250)
        limb=project(.41+N()*x*2.1,-2.09-.47*np.sqrt(x)+N()*.2*x+.039*np.sin(x*17.+i)*x,0.,(0,0,0),(0,0,0))
        trace(limb,3900,1,(.098,.38,.48),.083,'Ground light',1.05)
    starpoints(2100,.034,.60)


globals()[name]()
finish()
