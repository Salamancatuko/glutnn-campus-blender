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
    for k,ps in site['outlines'].items():
        for p in ps:
            ax.fill(*np.array(p).T,color='#35415b',alpha=.68)
    if (D/'scatter.npz').is_file():
        for k,v in np.load(D/'scatter.npz').items():
            if 'Canopy' in k or 'Copse' in k or 'Understory' in k:ax.scatter(*v[:,:2].T,s=7,c='#004920')
    if opt!='before':
        for obj in read(D/'plan.json')['areas']:
            xy=np.array(obj['points']);ax.fill(*xy.T,facecolor='#bb3931',alpha=.7)
    for k,(x0,y0,r) in ports.items():
        if a<x0<c and b<y0<d:ax.text(x0,y0,k,color='white',fontsize=9,bbox={'facecolor':'#be1b2d','alpha':.84,'pad':.5})
    ax.set_aspect('equal');ax.axis([a,c,b,d])
    ax.xaxis.set_major_locator(MultipleLocator(10 if w<190 else 20));ax.yaxis.set_major_locator(MultipleLocator(10 if h<180 else 20))
    ax.grid(alpha=.35)
    fig.savefig(D/('map_'+name+'.png'),dpi=105);plt.close(fig)
if __name__=='__main__':
    bounds={'west':(-395,-230,-184,137),'north':(-289,74,-49,206),'xiu':(-4,12,133,165),'train':(365,-191,567,-37),'lib':(62,-101,231,29),'A':(-26,-210,247,-45),'gym':(-212,-40,-28,117),'south':(-209,-251,312,20)}
    for k in args() or bounds:chart(k,bounds[k])
