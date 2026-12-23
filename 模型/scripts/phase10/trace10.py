"""Extract the outlines of the three pavilion inscriptions in photo 35 for low relief.
Input is only needed for regeneration. No source photographs are embedded in the model.
"""
from paths10 import *
from scipy.ndimage import map_coordinates,gaussian_filter,label,binary_closing
from PIL import Image,ImageDraw
import shapely as sh
def panel(a,quad,w,h,mode):
    # Rectify each narrow plane independently. Directly measure the pigment, do not guess lettering.
    x,y=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
    p=np.array(quad)/[729,1080]*[1302,1928]
    co=np.array([(1-x)*(1-y),x*(1-y),x*y,(1-x)*y]).transpose(1,2,0)@p
    r,g,b=[map_coordinates(z,[co[:,:,1],co[:,:,0]],order=1) for z in a.transpose(2,0,1)]
    if mode=='main':mask=(r>94)&(g>59)&(r-b>36)&(g-b>14)
    else:mask=(g-r>-18)&(b-r>-22)&(g>60)
    mask[:7]=mask[-7:]=False
    mask[:,:9]=mask[:,-9:]=False
    ids,k=label(mask)
    keep=np.bincount(ids.ravel())>=8
    keep[0]=False
    out=gaussian_filter(keep[ids].astype(float),.78)>.419
    return out
def polygonize(mask):
    h,w=mask.shape
    y,x=np.nonzero(np.diff(np.pad(mask.astype(int),((0,0),(1,1))),axis=1))
    segments=sh.box(x[::2],y[::2],x[1::2],y[::2]+1)
    polys=sh.union_all(segments).buffer(.61,quad_segs=2).buffer(-.62,quad_segs=2).simplify(.71,preserve_topology=True)
    v=[];f=[];edges=[];seen={}
    def idx(p):
        if p not in seen:
            seen[p]=len(v);v.append((p[0]/w-.5,.5-p[1]/h))
        return seen[p]
    for poly in sh.get_parts(polys):
        if poly.area<7:continue
        poly=sh.orient_polygons(poly,exterior_cw=True)
        for edge in [poly.exterior,*poly.interiors]:
            keys=[idx(p) for p in edge.coords]
            edges.extend(zip(keys[:-1],keys[1:]))
        for t in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
            ff=[idx(p) for p in list(t.exterior.coords)[:3]]
            if t.area<1e-6:continue
            if t.exterior.is_ccw:ff.reverse()
            f.append(ff)
    return np.array(v,'f'),np.array(f,'i'),np.array(edges,'i')
def build():
    a=np.array(Image.open(T/'official/35.jpg').crop((2526,1460,3828,3388)).convert('RGB'),float)
    spec={'main':([(276,294),(475,293),(476,373),(275,372)],360,148),
          'left':([(176,401),(235,402),(228,882),(164,880)],114,874),
          'right':([(527,403),(586,404),(624,887),(563,886)],111,874)}
    data={};out=Image.new('RGB',(370,1048),'#49211b')
    for j,(k,(p,w,h)) in enumerate(spec.items()):
        mask=panel(a,p,w,h,k)
        v,f,e=polygonize(mask);data[k]=v;data[k+'_f']=f;data[k+'_e']=e
        say(k,len(v),len(f),len(e))
        draw=ImageDraw.Draw(out);off=[(5,1),(57,164),(193,164)][j]
        for face in f:draw.polygon([tuple(u)for u in (v[face]*[w,-h]+[w/2,h/2]+off)],fill=['#e5bd60','#5ab7ae','#7acec3'][j])
    out.save(T/'relief.png')
    np.savez_compressed(S/'pavilion_relief.npz',**data)
if __name__=='__main__':build()