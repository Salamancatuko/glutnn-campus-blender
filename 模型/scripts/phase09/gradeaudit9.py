"""Diagnostic slopes in new areas with the original ground as a benchmark."""
from fit9 import *
z=np.load(TEMP9/'ground.npz');v=z['v'];t=z['t']
q=v[t].astype(float)
a,b,c=q.transpose(1,0,2)
n=np.cross(b-a,c-a);area=n[:,2]*.5
s=np.hypot(n[:,0],n[:,1])/n[:,2]
xy=q.mean(1)[:,:2]
m=inside(walk,xy)&~inside(special.buffer(.02),xy)
def stats():
    for k,g in read_shapes('tracks').items():
        i=inside(g,xy[m])
        if not i.any():continue
        l=area[m][i];o=s[m][i];p=xy[m][i]
        hot=l[o>.15].sum();crit=l[o>.2].sum()
        if hot<.08 and o.max()<.275:continue
        print(k,'%4.1f >15 %4.1f >20 %4.1f peak%4.1f'%(l.sum(),hot,crit,o.max()*100),np.round(p[np.argmax(o)],2))
    for g in parts(walk,minarea=.005):
        if g.area<.24:print('remnant',round(g.area,3),np.round(g.centroid.coords,2))
if __name__=='__main__':stats()