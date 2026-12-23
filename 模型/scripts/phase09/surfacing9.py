"""Quiet shared streets, crossings, subtle direction cues and drainage inlets."""
from roadbed9 import *
surf=road_tin
def direction(k,x,y,rev=False):
    x,y,t,w=at(k,x,y);dir=uv(t)*(-1. if rev else 1.)
    normal=left(dir)
    # Shaft, neck and swept head share one silhouette.
    return Polygon([np.asarray([x,y])+dir*a+normal*b for a,b in
            [(-1.7,-.11),(.39,-.11),(.13,-.62),(1.72,0),(.13,.62),(.39,.11),(-1.7,.11)]])
def marking_plan():
    f=aim['cross'];zebra=[];pad=[];ends=[];arrows=[];controls=[];paintlists={}
    for k,r in f.items():
        x,y=r['xy'];t=r['angle'];w=r['width'];u=uv(t);n=left(u)
        p=np.array([x,y])
        if r['style']=='zebra':
            count=7 if w>6 else 6
            bars=[rect(*(p+n*((i-(count-1)*.5)*.8)),3.12,.405,t) for i in range(count)]
            zebra+=bars;paintlists[k]=merge(bars)
        else:
            body=rect(x,y,2.54,w-.22,t)
            ends.extend([rect(*(p+u*side*1.353),.12,w-.22,t) for side in (-1,1)])
            pad.append(body);paintlists[k]=body
    for k,x,rev in [(40,260,False),(41,245,True)]:
        for y in [-197.2,-140.9]:
            arrow=direction(k,x,y,rev)
            arrows.append(arrow)
        # Restrained approach bar at the higher-footfall zebra pairs only.
        for cross in (['SouthEast','LakeEast'] if not rev else ['SouthWest','LakeWest']):
            r=f[cross];t=r['angle']
            h=np.array(r['xy'])+uv(t)*(1 if rev else -1)*3.85
            controls.extend([rect(*(h+j*left(uv(t))),.17,1.22,t) for j in (-1.71,0.,1.71)])
    return {'Env_Road_Crosswalks':merge(zebra),'P09_Paving_Inlays':merge(pad),
            'P09_Stone_Joints':merge(ends),'P09_Entry_Arrows':merge([*arrows,*controls])},paintlists
def shared(gaps):
    # Switch to the existing warm concrete at the foot-traffic districts in
    # s_4052712 and s_3623715. The vehicle loop retains its worn asphalt.
    concrete=[];joints=[];land=[]
    for k,a,b in [(56,8.40,8.6),(54,116.45,0.),(59,0.,0.),(58,9.,9.),(60,0.,0.),(61,6.,0.),(48,8.60,8.60),(57,91.,6.)]:
        l=lanes[k];last=l.length-b
        center=substring(l,a,last)
        active=center.buffer(width[k]/2+.025,cap_style='flat',quad_segs=8)
        concrete.append(active)
        for i,s in enumerate(np.arange(a+3.90,last-1.,4.38)):
            p,u=tf(l,s)
            joints.append(rect(*p,.020,width[k]-.08,ang(u)))
    c=merge(concrete)
    # Suppress narrow isolated strips on both sides of the existing forecourt.
    roof=merge([shapes['P08_Floor_TrainingCourt'],shapes['P08_Floor_Xiuya']])
    coords=uniongs([c],.002)
    q=coords.difference(roof.buffer(.01))
    j=merge(joints).intersection(q).difference(gaps.buffer(.14))
    return {'P09_Light_Courts':q,'P09_Concrete_Seams':j}
def supplies(safe):
    # Dark grates with a cast perimeter at regular bays on the shoulder.
    # These are finish details only; no claims about subsurface hydraulics.
    pts=[];frames=[];slots=[]
    for k in [40,41,44,45,46,47,49,50,51,52,54,55,56,57,59,62,64]:
        l=lanes[k];w=width[k];sp=32.8 if k in [40,41,56,54] else 53.
        for i,s in enumerate(np.arange(12.7,l.length-7,sp)):
            p,u=tf(l,s);n=left(u);t=ang(u)
            side=-1 if k==40 else 1 if k==41 else 2*(i%2)-1
            mid=p+n*side*(w/2-.255)
            pl=rect(*mid,.794,.32,t)
            if not campus.covers(pl) or safe.intersects(pl):continue
            if abs(Point(mid).distance(campus.boundary)-.255)>.041:continue
            if min(np.linalg.norm(np.array(h['xy'])-mid) for h in aim['junctions'])<8:continue
            frames.append(pl)
            slots.extend([rect(*(mid+u*q),.035,.197,t) for q in np.linspace(-.315,.315,11)])
            pts.append([k,*mid,t])
    return {'P09_Drain_Frames':merge(frames),'P09_Drain_Slots':merge(slots)},pts
def make():
    g=surf();marks,group=marking_plan()
    mask=merge([*marks.values(),yellow,shapes['P07_D04_Crossing']])
    drains,places=supplies(merge([mask,paving,bays]).buffer(.30))
    skins=shared(merge([mask,*drains.values()]))
    layers={};report={}
    for name,r in aim['cross'].items():
        p=group[name]
        visible=p.difference(paving).difference(yellow)
        applied=visible.intersection(newroad)
        report[name]=dict(**r,area=applied.area,coverage=applied.area/p.area)
    log('marking setbacks',[(k,round(t['coverage'],4))for k,t in report.items() if t['coverage']<.999])
    for name,geom in {**skins,**marks,**drains}.items():
        lift={'P09_Light_Courts':.004,'P09_Concrete_Seams':.0066,'P09_Paving_Inlays':.0082,'P09_Drain_Frames':.0088,'P09_Drain_Slots':.0116}.get(name,.010)
        v,t=g.clip(geom,lift)
        pack(layers,name,v,t)
    save_shapes('marks',dict(**marks,**skins,**drains))
    np.savez(TEMP9/'surfacing.npz',**layers)
    save(OUT/'treatments.json',dict(details=report,drains=places,counts=dict(Counter(r['style'] for r in report.values())),arrows=4,
        old_zebra=len(traffic['zebra']),old_humps=len(traffic['humps'])))
if __name__=='__main__':make()