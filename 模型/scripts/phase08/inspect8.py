from geo8 import *
from collections import Counter
# rays into the facade perpendicular to the chosen side. +U is right facing the building.
def basis(r):
    c,s=np.cos(np.radians(r)),np.sin(np.radians(r))
    return np.array([[c,s],[-s,c]])
def frame(b,n):
    # Origin at south edge of specified wing
    t=basis(b['rotation_z']);w=b['wings'][n]
    local=np.array((w['dx'],w['dy']))+np.array([0,-w['depth']/2])@basis(w['rotation_z'])
    return *(local@t+[b['x'],b['y']]),w['rotation_z']+b['rotation_z']
def south(k,n,u):
    x,y,r=frame(build[k],n)
    return u,y+(u-x)*math.tan(math.radians(r)),r
ports={'C01e':(-197,-62,90),'C01':(-227,-102,0),'C02':(-230,-180.5,0),
 'C03':(-324.,-192+(-5)*np.tan(np.radians(21))-7.5/np.cos(np.radians(21)),21),
 'C04':(-295,-150,90),'C04b':(-310,-106,90),'Clinic':(-338,-116,0),'C05':(-299,-25,90),
 'C07':(-315,48.5,0),'C10':(44,100,0),'C11':(61,137,0),'C12':south('C12',0,-254),
 'C13':(-176,177,0),'C14':(-91,164,0),'C15':(-131,108,0),
 'B03':(438,-173,15),'B04':(536,-139,20),
 'B03w':(434,-94,-90),'A01':(28,-32,0),'A02':(37,-74,0),'B02a':(154,-1,180),'D01':(-130,47,0)}
def token(k):return {'C01e':'C01','Clinic':'C04b','B03w':'B03'}.get(k,k)
def faces(k,alt=None):
    x,y,r=ports[k]
    b=build[token(k)]
    kk=b['id'];q=names[kk]
    p,t,c=mesh(kk)
    v=p.astype(float)-np.array((x,y,b['base_z']));v[:,:2]=v[:,:2]@basis(r).T
    zlo,zhi=.0,2.75
    j=v[t]
    mu=j.min(axis=1);mx=j.max(axis=1)
    sel=(mu[:,2]<zhi)&(mx[:,2]>zlo)&(mu[:,0]<5.2)&(mx[:,0]>-5.2)&(mu[:,1]<.74)&(mx[:,1]>-6)
    j=j[sel];mu=mu[sel];mx=mx[sel]
    n=np.cross(j[:,1]-j[:,0],j[:,2]-j[:,0])
    visible=(n[:,1]<-.0004)&(np.abs(n[:,1])>np.abs(n[:,0])*3)
    row=[]
    for i in np.flatnonzero(visible):
        w=q['materials'][c[sel][i]].replace('MAT_','')
        a,d=mu[i],mx[i]
        if d[0]-a[0]<.12 or d[2]-a[2]<.18:continue
        row.append((w,*(round(f,2) for f in (a[1],a[0],d[0],a[2],d[2]))))
    return sorted(set(row),key=lambda e:(e[1],e[2]))
if __name__=='__main__':
    ks=args() or list(ports)
    for k in ks:
        x,y,r=ports[k];b=build[token(k)]
        u=np.arange(.02,5.72,.5);X,Y=(np.stack((np.zeros(len(u)),-u),1)@basis(r)+[x,y]).T
        z,idx=sample(X,Y,flat+steps)
        print(k,round(y,2),b['base_z'],' '.join(f'{zz:.2f}'+('+' if j else '_') for zz,j in zip(z,idx)))
        row=faces(k)
        print(' '.join(str((v[0][:4],*v[1:])).replace(' ','') for v in row[:8]))
    