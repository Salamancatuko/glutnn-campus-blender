"""Diagnostic plan overlays, optional grade hot spots."""
from design9 import *
from sketch9 import views,plot
design=read_shapes('design');new=design['add'];ext=design['ext'];rd=design['roadway'];sw=design['walk']
rec=read(OUT/'alignment.json')
def inspect():
    bands=[];mask=merge([sw,paving,stairs,new])
    for k,r in rec['cross'].items():
        x,y=r['xy'];t,w=r['angle'],r['width'];n=left(uv(t));p=np.array([x,y])
        bands.append(rect(x,y,2.95,w-.39,t))
        a=np.array([np.array([x,y])+uv(t)*h+n*j*(w*.5+q) for j in [1,-1] for h in [-.67,0,.67] for q in [.08,.8,1.65]])
        dist=sh.distance(mask,sh.points(a))
        if dist.max()>.032 or bands[-1].intersection(yellow).area>0:print(k,'max unlanded',np.round(dist.reshape(2,-1).max(1),3),'humps',round(bands[-1].intersection(yellow).area,2))
    return [(ext,'#4d86ba'),(sw,'#bab9de'),(new,'#46b7ac'),(merge(bands),'#fcf26a')]
def main():
    extras=inspect()
    for key in sys.argv[1:] or views:
        plot(key,extras)
if __name__=='__main__':main()