"""Blender 4.3 gallery plates. Run make_gallery.sh to render.
All systems are synthetic. Orthographic stellar photometry uses additive kernel
splatting of emissive mesh vertices in Blender camera space. Thin solid contours
and line profiles are rendered by Cycles. The two passes share a linear film.
"""
import sys, math, os, bpy, numpy as np
from scipy.ndimage import gaussian_filter as gf, map_coordinates, zoom
from mathutils import Euler,Vector
from math import pi
argv=sys.argv[sys.argv.index('--')+1:]
name,output=argv[:2]
W=int(argv[2]); H=round(W*.625); unit=W/10
rng=np.random.default_rng({'sagui':827,'spectropath':371,'radialpaths':490,'sconce':607}[name])
N=rng.standard_normal
U=rng.random
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=False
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
def noise(x,y,scale,fall=.72,n=7):
    result=np.zeros_like(x)
    for i in range(n):
        size=max(8,int(12/scale))
        field=N((size,size)).astype('f')
        result+=fall**i*map_coordinates(field,(x/scale,y/scale),order=1 if i>=4 else 3,mode='grid-wrap')
        scale*=.5
    return result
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
def sagui():
    # Disc with sheared spiral associations, clumpy extinction and a warm bulge.
    angles=(35,-8,27);offset=(.33,.12,0)
    xy=np.linalg.inv(rot(angles)[:2,:2]) @ np.vstack([(X-offset[0]).ravel(),(Y-offset[1]).ravel()])
    x,y=xy.reshape((2,H,W));r=np.hypot(x,y)+.001;ang=np.arctan2(y,x)
    warp=noise(x,y,.52,.63,6)
    xn=x+.075*warp;yn=y-.081*noise(x,y,.72,.64,5)
    rr=np.hypot(xn,yn)+.0001; aa=np.arctan2(yn,xn)
    spiral=aa+3.18*np.log(.3+rr)+.17*np.sin(aa*3+rr)+.19*np.cos(aa+rr*1.6)
    dust=noise(xn,yn,.25,.8,7)
    tufts=noise(xn,yn,.078,.73,5)
    swirls=noise(xn,yn,.63,.78,8)
    floc=np.cos(2*spiral+.18*swirls)
    arms=np.exp(3*(floc-1))
    a2=np.exp(5*(np.cos(3*spiral+1.65+.28*swirls)-1))
    extent=np.exp(-(r/3.35)**3.8)
    lane=np.exp(-5*(1-np.cos(2*spiral-.72+.24*swirls)))
    extinction=np.exp(-np.exp(.71*dust+.34*tufts)*(.33+4.9*lane)*np.minimum(1,r/.76)*extent)
    clouds=np.exp(.74*dust+.34*tufts+.22*swirls).clip(.02,12)
    emit(extinction*extent*np.exp(-r/1.75)*(.16+.68*arms+.19*a2),(.84,.53,.35))
    emit(extinction*extent*(.05+arms+.56*a2)*clouds*np.clip(r*.8,0,1)*.36,(.11,.66,1.8))
    emit(extent*clouds*(.04+arms+lane*.28)*np.clip(r,.2,1)*.11,(2.80,.58,.029))
    emit(1.16*np.exp(-(r/.71)**1.2)*(.3+.7*extinction),(1,.54,.21))
    emit(np.exp(-(r/.235)**1.5)*3+np.exp(-r/.049)*16,(1,.75,.42))
    # Star formation follows multiple strands with locally correlated knots.
    for k in range(2):
        m=6200
        radius=.20+3.9*rng.beta(1.84,2.28,m)
        t=rng.integers(0,2,m)*pi-3.18*np.log(.3+radius)+.078*N(m)+.24*k
        t-=.17*np.sin(t*3+radius)+.19*np.cos(t+radius*1.6)
        u,v=np.cos(t)*radius,np.sin(t)*radius
        pick=rng.integers(m,size=430000)
        width=(rng.lognormal(-3.27,.91,m)).clip(.01,.26)[pick]
        field=photometry(u[pick]+N(len(pick))*width,v[pick]+N(len(pick))*width,N(len(pick))*.05,
                         rng.lognormal(-.73,1.45,len(pick)),angles,offset,'Young associations')
        field=mist(field,[.003,.009,.035,.11],[.32,.24,.27,.17])*(unit/200)**2
        emit(.49*field*(.025+.975*extinction),[(.095,.31,.8),(.62,.08,.021)][k])
    # Sparse unresolved disc stars.
    rad=rng.gamma(2.4,.96,680000);t=U(len(rad))*pi*2
    stars=photometry(np.sin(t)*rad,np.cos(t)*rad,N(len(rad))*.18,rng.lognormal(-3.28,1.56,len(rad)),angles,offset)
    emit(mist(stars,[.0028,.015],[.72,.3])*extinction*(unit/200)**2,(1.,.71,.4))

    img[:]*=0.255
    starpoints(3600,.075,1.3)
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
def radialpaths():
    # Ridges are equally spaced in the depth coordinate from the programme demonstration.
    import json
    d=json.load(open(argv[3]))
    rotm=rot((-47,3,7));off=np.array([.12,.0,-.1])
    def frame(points):
        return (points-np.array([0,0,.72]))@rotm.T+off
    for t,a in d['lines']+[[0,l] for l in d['rim']]:
        major=round(t*100)%20==0
        c=(1.9,1.32,.71) if major else (.73,.42,.18)
        curve(frame(np.column_stack([a,np.full(len(a),t*d['height'])])),c,.007 if major else .003)
    linespass()
    vs=np.array(d['verts'],dtype='f')
    p=vs[rng.integers(0,len(vs),1160000)]
    depth=p[:,2]/d['height']
    bins=(p[:,0]+p[:,1]*.28>0)
    p+=N(p.shape)*np.array([.034,.06,.061])*rng.lognormal(-.1,1.17,len(p))[:,None]
    cloud=frame(p)
    for j in range(2):
        t=bins==j
        luminosity=rng.lognormal(-2.15,1.9,t.sum())*(depth[t]**2+.06)
        a=photometry(*cloud[t].T,luminosity,label='Starlight along a depth surface')
        emit(mist(a,[.0022,.007,.027,.13],[.42,.4,.24,.55])*(unit/200)**2,[(.036,.48,.89),(1.,.24,.039)][j])
        x,y=d['centres'][j]
        px,py,_=frame(np.array([x,y,d['height']]))
        r=np.hypot(X-px,Y-py)
        emit(3.9*np.exp(-r/.088)+8*np.exp(-r/.024),[(.43,.85,1.),(1.,.64,.29)][j])
    starpoints(3600,.09,.81)
def spectropath():
    # A family of asymmetric double Gaussian profiles in an oblique 3D view.
    mat=rot((-57,0,-15))
    def profile(x,t):
        a=np.exp(-.5*((x+.94-1.25*t)/(.48+.18*t))**2)
        b=np.exp(-.5*((x-1.26+.52*t)/(.4+.19*t))**2)
        y=3.42*(.82-.59*t)*a+2.86*(.33+.66*t)*b+.26*np.exp(-.5*((x+.27)/1.67)**2)
        return (np.column_stack([x,np.broadcast_to(3.72*(t-.5),x.shape),(y-1.22)*.84]) @ mat.T)+np.array([.24,-.23,0])
    for i,t in enumerate(np.linspace(0,1,80)):
        x=np.linspace(-6.2,6.2,610)
        c=np.interp(t,[0,.56,1],[.1,.45,1.])
        rgb=(c,.23+.24*np.sin(t*pi),1.05*(1-t)**1.84+.042)
        major=(i%13==0)
        curve(profile(x,t),tuple(q*(2.3 if major else .67) for q in rgb),.009 if major else .0041)
    linespass()
    for k in range(3):
        n=508000
        x=N(n)*2.4
        t=U(n)
        q=np.clip((1.12-k*.42-t)*2+.3,0,1)*np.clip((t-.56+k*.42)*2+.4,0,1)
        pts=profile(x,t)
        pts+=N((n,3))*rng.lognormal(-2.5,1.36,n)[:,None]
        a=photometry(*pts.T,rng.lognormal(-2.75,1.8,n)*q,label='Line emission')
        emit(mist(a,[.002,.009,.044,.21],[.59,.3,.33,.85])*(unit/200)**2,[(1,.26,.049),(.57,.44,.56),(.04,.44,.92)][k])
    starpoints(3100,.085,.65)
def sconce():
    # Finite 3D Voronoi ridges trace an illustrative filament network.
    from scipy.spatial import Voronoi
    base=Voronoi(rng.uniform(-10,10,(835,3)))
    p=base.vertices.copy()
    shift=np.argmin(np.linalg.norm(p,axis=1))
    p+=np.array([.48,-.15,0])-p[shift]
    e=set()
    for face in base.ridge_vertices:
        for a,b in zip(face,face[1:]+face[:1]):
            if min(a,b)<0:continue
            if np.max(abs(p[[a,b],:2]))>8.6 or np.max(abs(p[[a,b],2]))>2.5:continue
            e.add((min(a,b),max(a,b)))
    edge=np.array(sorted(e))
    A,B=p[edge[:,0]],p[edge[:,1]]
    m=len(edge);d=np.linalg.norm(A-B,axis=1)
    big=(edge==shift).any(axis=1)
    spine=N((m,3))*.127*d[:,None]
    richness=rng.lognormal(-.3,.72,m)*(1+big*4)*np.exp(-.85*np.abs(A[:,2]+B[:,2])*.5)
    for k in range(2):
        n=1140000
        t=U(n)[:,None]
        q=(richness*d);i=rng.choice(m,n,p=q/q.sum())
        pos=(1-t)*A[i]+t*B[i]+np.sin(t*pi)*spine[i]
        cx,cy,cz=pos.T
        wander=.09*np.sin(t[:,0]*pi)
        pos[:,0]+=wander*(np.sin(cy*5+cx*3+cz*2)+.37*np.sin(cy*21+cx*13+cz))
        pos[:,1]+=wander*(np.sin(cx*8+cy*2-3*cz)+.42*np.sin(cx*19+cz*14))
        width=rng.lognormal(-3.8+k*.83,1.02,n)
        pos+=width[:,None]*N(pos.shape)
        mass=rng.lognormal(-2.82,1.91,n)
        a=photometry(*pos.T,mass,label='Filament tracers')
        lum=mist(a,[.003,.011,.042,.18],[.45,.39,.43,.54])*(unit/200)**2
        emit(lum,[(.082,.46,1.04),(.45,.17,.057)][k])
    n=270000
    idx=np.unique(edge)
    prob=rng.lognormal(-.2,1.46,len(idx))*np.exp(-1.5*np.abs(p[idx,2]))
    prob[idx==shift]=prob.max()*2.2
    pts=p[rng.choice(idx,n,p=prob/prob.sum())]+N((n,3))*rng.lognormal(-2.35,1.13,n)[:,None]
    a=photometry(*pts.T,rng.lognormal(-2.1,1.94,n),label='Galaxy groups')
    emit(mist(a,[.0024,.014,.063,.19],[.46,.34,.29,.38])*(unit/200)**2,(1.31,.52,.097))
    img[:]*=.53
    starpoints(2300,.082,.81)

globals()[name]()
finish()
