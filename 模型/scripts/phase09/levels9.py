"""Graded links on both sides of the northern loop. Dimensions in metres."""
from design9 import *
def flights():
    return [
        dict(key='College',p=[67,2.49],q=[67,8.47],width=3.28,lower=10.203,upper=12.459,steps=14,mid=1.46,landing=1.84),
        dict(key='Xiuya',p=[67,17.98],q=[67,24.04],width=3.28,lower=12.562,upper=14.766,steps=14,mid=1.50,landing=2.16),
        dict(key='Median',p=[253.81,-129.58],q=[250.72,-129.58],width=2.68,lower=2.53,upper=4.039,steps=9,mid=0.,landing=1.37),
        dict(key='C11',p=[95.98,143.],q=[95.28,143.],width=1.76,lower=24.817,upper=25.149,steps=3,mid=0.,landing=.24),
        dict(key='Library',p=[153.15,14.812],q=[149.98,14.36],width=2.03,lower=6.358,upper=8.171,steps=11,mid=0.,landing=1.76)]
def frame(f):
    a,b=[np.array(f[k]) for k in ('p','q')];l=np.linalg.norm(b-a)
    u=(b-a)/l;v=left(u)
    return a,u,v,l
def loc(f,xy):
    a,u,v,l=frame(f)
    return (xy-a)@u,(xy-a)@v
def chunk(f,x0,x1,w=None,shift=0):
    a,u,v,l=frame(f);w=f['width'] if w is None else w
    return Polygon([a+u*s+v*(shift+d*w*.5) for s,d in [(x0,-1),(x1,-1),(x1,1),(x0,1)]])
def plan(f):
    a,u,v,L=frame(f);n=f['steps'];m=f['mid'];rise=(f['upper']-f['lower'])/n
    run=(L-m)/(n-1-int(m>0))
    x=0;steps=[]
    for i in range(n):
        d=m if m and i==n//2-1 else run
        if i==n-1:d=0.
        steps.append((x,x+d,f['lower']+(i+1)*rise));x+=d
    assert abs(steps[-1][0]-L)<1e-7
    return steps
def interval(f):
    a,u,v,l=frame(f)
    return chunk(f,0.,l,f['width']+.36)
def landing_z(f,t):
    a,u,v,l=frame(f)
    return f['lower']+(f['upper']-f['lower'])*np.clip(t/l,0.,1.)
if __name__=='__main__':
    for f in flights():
        x0,u,v,l=frame(f)
        print(f['key'],'dimensions',l,plan(f)[0],interval(f).distance(decks))
        for t in [-f['landing'],0,l,l+f['landing']]:
            p=x0+u*t
            print(p.round(2),np.round([height(*(p+v*e))+.065 for e in [-1.55,-1,0,1,1.55]],3),round(Point(p).distance(decks),3))