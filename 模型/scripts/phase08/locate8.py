from geo8 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.ticker import MultipleLocator
from inspect8 import ports
site=read(Q/'site.json')
def chart(name,bounds,opt='before'):
    a,b,c,d=bounds;w,h=c-a,d-b
    fig,ax=plt.subplots(figsize=(11,min(14,10*h/w+.7)),layout='constrained')
    step=.4
    x=np.arange(a-1,c+1,step);y=np.arange(b-1,d+1,step)
    xx,yy=np.meshgrid(x,y);z=ground(xx,yy)
    ax.imshow(z,extent=(x[0],x[-1],y[0],y[-1]),origin='lower',cmap='YlGn_r',alpha=.51)
    gr=ax.contour(x,y,z,levels=np.arange(-12,32,.5 if w<150 else 1),colors='#2d7268',linewidths=.56,alpha=.67)
    ax.clabel(gr,fontsize=8)
    def tri(k,col):
        p,t,_=mesh(k);ar,g,ctr=tfaces(k)
        i=(ar>.00001)&(ctr[:,0]>a-20)&(ctr[:,0]<c+20)&(ctr[:,1]>b-20)&(ctr[:,1]<d+20)
        if i.any():ax.add_collection(PolyCollection(p[t[i],:2],facecolor=col,edgecolor='none',antialiased=False))
    for k in flat+steps:
        if k in ['Env_Track_And_Pitch']:tri(k,'#c6a18e')
        else:tri(k,'#b9764d' if k in steps else '#657f90' if k.startswith('Env_Road_') else '#e9b95a')
    for lab in ['paving','joins','annex']:
        data=np.load(D/(lab+'.npz'))
        for k in data.files:
            if k.startswith('P08_Floor') and not k.endswith('__tri') and k+'__tri' in data:
                p,t=data[k],data[k+'__tri']
                ax.add_collection(PolyCollection(p[t,:2],facecolor='#8dadd5',edgecolor='none',antialiased=False))
    for nm,rows in read(D/'components.json').items():
        for idx,mat,u,v,z,U,V,Z,n in rows:
            if u>c or v>d or U<a or V<b or n<8 or U-u<.2 or V-v<.2:continue
            if z>9.86 or Z<0:continue
            ax.fill([u,U,U,u],[v,v,V,V],fc='#24213e',alpha=.4)
    for k,v in np.load(D/'plant_fit.npz').items():
        if k not in ('GN_Grass','P07_Live_Grass'):ax.scatter(*v[:,:2].T,s=11 if ('Canopy' in k or 'Copse' in k) else 3,c='#004920')
    for k,r in read(D/'route_pass9.json')['paths'].items():
        ax.plot(*np.array(r['points']).T,color='red',lw=1.8)
    for k,r in read(D/'profile_delivery.json')['segments'].items():
        if k in ('NorthTrack','Sculpture'):ax.plot(*np.array([q[1:3] for q in r]).T,color='red',lw=1.9)
    ax.set_aspect('equal');ax.axis([a,c,b,d])
    ax.xaxis.set_major_locator(MultipleLocator(5 if w<190 else 20));ax.yaxis.set_major_locator(MultipleLocator(5 if h<180 else 20))
    ax.grid(alpha=.35)
    fig.savefig(D/('map_'+name+'.png'),dpi=105);plt.close(fig)

if __name__=='__main__':
    bounds={'eastArch':(454,-156,520,-66),'teaching':(93,-209,155,-109),'track':(-168,-18,-54,22),'square':(212,-94,294,-2),'gate':(190,-255,310,-190)}
    for k in args() or bounds:chart(k,bounds[k])