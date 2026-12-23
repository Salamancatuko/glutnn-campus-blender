"""Apply the verified local earthworks, stairs, and paving. Run only on P07."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *
def retarget():
    report={}
    def take(k,p,d):
        x,y,z=p
        return bool((-94<x<-88 and 155.86<y<163.66) or (-135.65<x<-126.35 and 98.89<y<106.96) or (533.3<x<538.7 and -157.<y<-140.66))
    report['pad']=restrict(get('Env_Pad_Stairs'),take)
    report['extra']=restrict(get('P07_Terrace_Links'),lambda k,c,d:c.x<-300)
    def east(k,c,d):
        return bool(187.15<c.x<192.15 and -58.39<c.y<-44.9 and k in ('MAT_Concrete_Plaza','MAT_Shrub_Green','MAT_Metal_DarkGray','MAT_Metal_Stainless') and c.z<7.5)
    for key in ['B02a_Library','P06_Trim_B02a_Library']:report[key]=restrict(get(key),east)
    def admin(k,p,d):
        if not (144.9<p.x<154.1 and -91.3<p.y<-78.76 and p.z<7.65):return False
        if k in ('MAT_Concrete_Plaza','MAT_Stone_AshlarCool') and 7.1<d.x<7.93:return True
        if k in ('MAT_Metal_Stainless','MAT_Metal_DarkGray') and d.x<7.5:return True
        if d.x<.95 and k in ('MAT_Stone_AshlarCool','MAT_Shrub_Green') and p.y<-85.91:
            def align(pt):
                # Maintain planter depth at the top of the regraded lower run.
                q=min(1,max(0.,(-85.825-pt.y)/4.80))
                pt.z+=.82*q
            return align
        return False
    for key in ['B02b_Admin','P06_Trim_B02b_Admin']:report[key]=restrict(get(key),admin)
    log('targeted solids',report)
    assert report['pad']>180 and report['extra']>60
    return report
def hand(b,ax,ya,yb,z0,z1,w):
    for s in (-1,1):
        x=ax+s*w
        balustrade(b,(x,ya,z0),(x,yb,z1))
def newstairs(plan,ground):
    for k,f in plan['flights'].items():
        b=BuildingBM();build_stair(b,k,f,ground)
        if k=='B02a_E':
            # Structural slab clear of the transverse walk below the eastern gallery.
            for x in [187.47,191.97]:
                balustrade(b,(x,-45.22,6.39),(x,-38.42,6.36))
                b.box((.19,6.95,.19),(x,-41.76,6.34),base)
                b.box((.28,7.04,.38),(x,-41.73,6.09),st)
                # Lower and upper supports clear the opening at -48.4 to -45.3
                for y in (-49.19,-44.32,-38.66):
                    h=6.15 if y>-48 else 4.70
                    bed=hit(ground,x,y)-.3
                    b.box((.34,.48,h-bed),(x,y,(h+bed)/2),st)
                    b.box((.39,.56,.26),(x,y,h-.13),base)
            b.box((.38,10.27,.44),(187.32,-50.43,5.10),'MAT_Shrub_Green',rot_x_deg=18.8)
        if k=='C13':
            balustrade(b,(-187.98,175.10,17.205),(-178.1,175.10,17.205))
        if k=='C12':
            balustrade(b,(-268.84,169.17,16.04),(-257.7,171.25,16.04))
        publish_mesh(b,'P08_Stair_'+k)
    b=BuildingBM()
    runs=[(-90.535,-85.825,2.952,4.09,8),(-83.575,-78.8,4.09,6.09,12)]
    for y0,y1,z0,z1,n in runs:
        f=dict(x=149.5,y0=y0,y1=y1,width=7.22,z0=z0,z1=z1,counts=[n],rest=0,rise=(z1-z0)/n,run=(y1-y0)/n,rails=True)
        build_stair(b,'Admin',f,ground)
    b.box((7.41,2.253,1.9),(149.5,-84.70,3.14),con)
    hand(b,149.5,-85.832,-83.56,4.09,4.19,3.69)
    publish_mesh(b,'P08_Stair_Admin')
    save(D/'admin_runs.json',runs)
def main():
    assert sha(B.filepath)==SEED==sha(H/'00_phase07_master'/master.name)
    plan=read(D/'plan.json');data=np.load(D/'paving.npz')
    assert read(D/'grade_review.json')['final_peak']<-.01
    for k in data.files:
        if k.endswith('__tri'):continue
        if k not in plan['geometry']:
            o=get(k);assert np.allclose(o.matrix_world,np.eye(4))
            if not np.array_equal(coords(o),data[k]):update(o,data[k])
        else:
            d=plan['geometry'][k]
            slab(k,data[k],data[k+'__tri'],d['mat'],d['drop'],d['mode']=='reuse')
    C.view_layer.update()
    report=retarget()
    ground=collider([ter]);newstairs(plan,ground)
    if 'test' in args():return
    write_file('campus_phase08_walks',dict(seed=SEED,paving_sha256=sha(D/'paving.npz'),removed=report))
if __name__=='__main__':main()