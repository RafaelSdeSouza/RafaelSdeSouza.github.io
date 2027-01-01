"""A synthetic RadialPaths example. Run with Python, then Blender render_depth.py.
No observational data. Use eight neighbours with edge length 1 or sqrt(2).
See https://github.com/RafaelSdeSouza/radialpaths/blob/main/src/radialpaths/geometry.py.
"""
import json,sys
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
import contourpy

x = np.arange(-250,251)/50
y = np.arange(-160,161)/50
X,Y = np.meshgrid(x,y)
def ell(a,b,s,t,angle=0):
    u,v = X-a,Y-b
    return np.exp(-((u*np.cos(angle)+v*np.sin(angle))/s)**2-((v*np.cos(angle)-u*np.sin(angle))/t)**2)
mass = (ell(-1.68,-.48,1.84,1.49,-.32) + .94*ell(1.57,.44,1.77,1.47,.62)
        +.39*ell(-3.2,.47,1.24,.61,-.38)+.45*ell(.64,-.74,1.46,.63,.20)
        +.32*ell(3.03,1.7,1.22,.38,-.13)+.29*ell(-2.3,-1.75,.82,.42,.28))
mask=mass>.298
assert ndimage.label(mask)[1]==1 and not mask[[0,-1],:].any() and not mask[:,[0,-1]].any()
def point(a,b):return int(np.argmin((X-a)**2+(Y-b)**2))
centres=[point(-1.68,-.48),point(1.58,.44)][:int(sys.argv[2]) if len(sys.argv)>2 else 2]
ids=np.arange(mask.size).reshape(mask.shape)
src=[];dst=[];cost=[]
for dy,dx in ((0,1),(1,1),(1,0),(1,-1)):
    others=np.roll(ids,(-dy,-dx),axis=(0,1))
    cells=mask & mask.ravel()[others]
    src.extend(ids[cells]);dst.extend(others[cells]);cost.extend(np.full(cells.sum(),np.hypot(dx,dy)))
graph=sparse.csr_matrix((cost,(src,dst)),shape=(mask.size,mask.size))
graph=graph+graph.T
boundary=mask & ndimage.binary_dilation(~mask,structure=np.ones((3,3)))
dist=dijkstra(graph,indices=centres).reshape(len(centres),*mask.shape)
c=dist.min(0)
b=dijkstra(graph,indices=ids[boundary],min_only=True).reshape(mask.shape)
z=np.zeros_like(mass)
z[mask]=b[mask]/(c[mask]+b[mask])
assert np.allclose(z.ravel()[centres],1) and z[boundary].max()==0
owner=np.argmin(dist,axis=0)
height=2.07
# Display mesh. Heights are the complement of relative depth, not light intensity.
verts=np.stack([X,Y,z*height],-1)[mask]
index=np.zeros_like(ids);index[mask]=np.arange(mask.sum())
good=mask[1:,1:]&mask[1:,:-1]&mask[:-1,1:]&mask[:-1,:-1]
faces=np.stack([index[:-1,:-1],index[:-1,1:],index[1:,1:],index[1:,:-1]],-1)[good]
field=contourpy.contour_generator(x=x,y=y,z=z)
lines=[]
for t in np.arange(.05,1,.05):
    for a in field.lines(t):
        if len(a)>9:
            lines.append([round(t,3),a.round(5).tolist()])
rim=contourpy.contour_generator(x=x,y=y,z=ndimage.gaussian_filter(mask.astype(float),1.6)).lines(.5)
data=dict(verts=verts.round(5).tolist(),faces=faces.tolist(),owner=owner[:-1,:-1][good].tolist(),height=height,
          lines=lines,rim=[a.round(5).tolist() for a in rim],centres=[[X.ravel()[i],Y.ravel()[i]] for i in centres])
with open(sys.argv[1],'w') as out:json.dump(data,out,separators=(',',':'))
