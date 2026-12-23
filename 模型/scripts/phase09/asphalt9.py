"""Reproject MAT_Road_Campus's existing RoadV dust band onto the outer radius.
No new shaders. Do not alter the road's original coordinates or material slots."""
from roadbed9 import *
def adjust():
    data0=np.load(Q/'terrain.npz')
    piece=np.load(TEMP9/'pave9.npz')
    street=merge([campus,ext]).buffer(.028,quad_segs=4).buffer(-.028,quad_segs=4)
    # Index each rim segment instead of a 10 km polyline per vertex.
    chain=[]
    for g in parts(street):
        for ring in [g.exterior,*g.interiors]:
            xy=sh.get_coordinates(ring)
            chain.append(np.stack([xy[:-1],xy[1:]],1))
    tree=sh.STRtree(sh.linestrings(np.vstack(chain)))
    def rim(xy):
        pt=sh.points(xy)
        return sh.distance(pt,tree.geometries[tree.nearest(pt)])
    def ease(values,depth):
        # A flat value at 3/8 of a half-lane avoids artificial wheel ruts
        # across the radius. Retain the texture wear near both host lanes.
        mag=np.minimum(abs(values-.5),np.maximum(.375,.5-depth/5.20))
        return .5+np.sign(values-.5)*mag
    out={};report={}
    for key in deck_names[:2]:
        xy=data0[key][:,:2];attrs=data0[key+'__RoadV'].copy()
        assert np.array_equal(xy,data[key][:,:2])
        m=inside(ext.buffer(.465,quad_segs=4),xy)&(abs(attrs-.5)>.377)
        a=attrs.copy();a[m]=ease(attrs[m],rim(xy[m]))
        report[key]=int(np.sum(np.abs(a-attrs)>.0001));out[key]=a.astype('f')
    k='P09_Road_Returns'
    xy=piece[k][:,:2].astype(float)
    vv=road_attr(xy)
    rr=rim(xy)
    av=ease(vv,rr)
    # A new vertex on a shared edge takes the interpolated value at that
    # exact location, irrespective of the two possible signs of RoadV.
    host=[];ends=[]
    for key in deck_names[:2]:
        v=data0[key][:,:2];t=data[key+'__tri']
        e=np.sort(np.column_stack([t.ravel(),np.roll(t,-1,1).ravel()]),axis=1)
        ii,c=np.unique(e,axis=0,return_counts=True);j=ii[c==1]
        host.append(v[j]);ends.append(out[key][j])
    seg=np.vstack(host).astype(float)
    tr=sh.STRtree(sh.linestrings(seg))
    idx=tr.nearest(sh.points(xy))
    a,b=seg[idx].transpose(1,0,2);t=b-a
    dist=np.clip(((xy-a)*t).sum(1)/np.maximum(1.e-10,(t*t).sum(1)),0.,1.)
    gap=np.linalg.norm(xy-a-dist[:,None]*t,axis=1)
    aa,bb=np.vstack(ends)[idx].T
    w=blend((.111-gap)/.101)
    av=av*(1.-w)+(aa*(1.-dist)+bb*dist)*w
    report[k]=int(np.sum(np.abs(vv-av)>.001))
    out[k]=av.astype('f')
    assert all(np.isfinite(a).all() and a.min()>=0 and a.max()<=1 for a in out.values())
    log('reprojected shoulder vertices',report)
    np.savez(TEMP9/'asphalt9.npz',**out)
    save(OUT/'road_attr.json',dict(updated=report,blend=.101,affected_radius=.465))
if __name__=='__main__':adjust()