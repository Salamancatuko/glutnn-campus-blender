"""Blend the crest approach into C14's existing west landing.
Run after roadbed9 and before edge9. Neither the stair, the original P08
landing nor a single XY on the graded ground or west walk is replaced.
"""
from paths9 import *
from cover9 import area2
def mix(x):
    x=x.clip(0.,1.)
    return x*x*(3.-2.*x)
def fold(vert,soil=False):
    val=vert.copy()
    x,y,z=vert.astype(float).T
    use=(x>-95.48)&(x<-92.65)&(y>155.48)&(y<158.0)
    x,y,z=x[use],y[use],z[use]
    # The original sloping west edge becomes straight at y=156.
    line=-93.19000244+np.maximum(0.,156.-y)*.23525
    s=line-x
    north=np.maximum(0.,y-156.42)
    ledge=np.interp(y,[155.64774,156.,156.28181,156.33,156.42],
                        [15.169195,15.150411,15.1480255,15.15,15.15])
    # Spread the short step from the last metre of footway over the full
    # sidewalk width. Only the retained strip behind the new tie rises north.
    target=ledge+np.hypot(np.maximum(0.,s)*.135,north*.221)
    end=mix((157.689-y)/.29) if soil else mix((157.94-y)/.4)
    weight=mix((y-155.48)/.45)*end*mix((2.14-s)/1.55)*mix((s+.44)/.32)
    if soil:target=np.minimum(z,target-.064)
    val[use,2]=z+(target-z)*weight
    return val
def stats(v,t):
    a,b,c=v[t].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a);area=n[:,2]*.5
    x=((a+b+c)/3)[:,:2]
    g=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
    assert area.min()>0
    order=np.argsort(g)
    return dict(area=area.sum(),over15=area[g>.15].sum(),over25=area[g>.25].sum(),over50=area[g>.5].sum(),p99=np.interp(.99,np.cumsum(area[order])/area.sum(),g[order]),peak=g.max(),xy=x[g.argmax()])
def tie():
    g=dict(np.load(TEMP9/'ground.npz'))
    p=dict(np.load(TEMP9/'pave9.npz'))
    k='P09_Walk_West';z='P08_Floor_Lower_C14'
    v0,w0=g['v'],p[k]
    w=fold(w0);v=fold(v0,True)
    changes={}
    for name,a,b in [('ground',v0,v),('footway',w0,w)]:
        assert np.array_equal(a[:,:2],b[:,:2])
        moved=b[:,2]!=a[:,2]
        points=b[moved]
        assert .025<abs((b-a)[:,2]).max()<.262
        changes[name]=dict(vertices=int(moved.sum()),xy_min=points.min(0)[:2],xy_max=points.max(0)[:2],dz_mm=[float(y) for y in np.round([np.min(b[:,2]-a[:,2])*1000,np.max(b[:,2]-a[:,2])*1000],3)])
    t=p[k+'__tri']
    original=np.load(TEMP9/'survey.npz')[z]
    x,y,h=original[abs(original[:,0]+93.19)<.001].T
    ids=np.argsort(y)
    def lip(a):
        edge=a[(abs(a[:,0]+93.19)<.0003)&(a[:,1]>=155.9999)&(a[:,1]<156.421)]
        assert len(edge)>=6
        return float(abs(np.interp(edge[:,1],y[ids],h[ids])-edge[:,2]).max())
    changes.update(lip_before=lip(w0),lip_after=lip(w))
    assert changes['lip_before']>.08 and changes['lip_after']<.001
    log(changes)
    summary=stats(w,t)
    log('west',summary)
    if 'test' in sys.argv:
        from cover9 import run
        f=np.load(TEMP9/'faces_cover9.npz')
        layer={'ground':v[g['t']].astype(float),'sha':str(f['sha']),k:w[t].astype(float),z:f[z]}
        run(layer,TEMP9/'trial_clearance.json')
    else:
        p[k]=w;g['v']=v
        state=read(OUT/'pavements.json')
        state['additions']['West']=summary
        np.savez(TEMP9/'pave9.npz',**p)
        np.savez(TEMP9/'ground.npz',**g)
        save(OUT/'pavements.json',state)
        save(OUT/'c14_level.json',changes)
if __name__=='__main__':tie()
