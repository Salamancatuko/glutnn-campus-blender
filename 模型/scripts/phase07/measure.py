"""Independent measurements on final triangles, never on the solver's control points."""
from civilplan import *
from matplotlib.tri import Triangulation,LinearTriInterpolator
import sys
def areaslope(p,t):
    a,b,c=p[t].astype(float).transpose((1,0,2))
    n=np.cross(b-a,c-a)
    return n[:,2]*.5,np.linalg.norm(n[:,:2],axis=1)/np.maximum(1.e-12,np.abs(n[:,2])),(a+b+c)/3.
def sampler(p,t):
    return LinearTriInterpolator(Triangulation(*p[:,:2].T,triangles=t),p[:,2])
def evaluate(d,detailed=False):
    rep={}
    for k in [ter,*surfaces]:
        p=d[k];t=d[k+'__tri']
        area,slope,ctr=areaslope(p,t)
        if np.any(area<=0):print('INVALID',k,len(np.flatnonzero(area<=0)),area.min())
        z=np.argsort(slope)
        vals=np.interp([.5,.9,.99,.999,1],np.cumsum(area[z])/area.sum(),slope[z])
        print(k.replace('Env_Road_',''),len(p),round(area.sum()),'grade%',np.round(vals*100,2).tolist(),'m²>15',round(area[slope>.15].sum(),2),'m²>80',round(area[slope>.8].sum(),2))
        rep[k]=dict(verts=len(p),triangles=len(t),area=area.sum(),quantiles=vals,over15=area[slope>.15].sum(),over80=area[slope>.8].sum())
        if detailed:
            for lim in ([.85] if k==ter else [.16]) if k not in ['P07_Footways'] else [.36]:
                high=slope>lim;qq,ii=np.unique((ctr[high,:2]/8).round().astype(int),axis=0,return_inverse=True);ex=np.bincount(ii.ravel(),weights=area[high])
                if len(qq)>0:print(k,'worst',ctr[slope.argmax()].round(2),'hotspots',np.column_stack([qq*8,ex]).round(1)[np.argsort(-ex)[:6]].tolist())
    return rep
def profiles(data):
    test=sampler(data[ter],data[ter+'__tri'])
    gs=[];lengths=[];worst=[]
    for k,(l,w,t) in streets.items():
        s=np.linspace(0,l.length,1+int(np.ceil(l.length/.6)))
        xy=sh.get_coordinates(sh.line_interpolate_point(l,s))
        h=test(*xy.T)
        delta=np.diff(s)
        g=np.abs(np.diff(h)/delta)
        gs.extend(g);lengths.extend(delta)
        if g.max()>.116:
            worst.append([float(g.max()),str(k),xy[g.argmax()].round(2).tolist()])
    gs=np.array(gs);lengths=np.array(lengths)
    print('actual road centre',len(gs),sum(lengths),np.round(100*np.quantile(gs,[.5,.99,.999,1.]),2),'excess',lengths[gs>.15].sum(),sorted(worst,reverse=True)[:3])
    return dict(step=.6,metres=lengths.sum(),max_grade=float(gs.max()),over_15=lengths[gs>.15].sum())
if __name__=='__main__':
    result=np.load(D/'terrain.npz')
    rep=evaluate(result,'--more' in sys.argv)
    rep['profiles']=profiles(result)
    dump(D/'terrain_metrics.json',rep)
