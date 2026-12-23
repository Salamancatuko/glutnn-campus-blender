"""Vehicle clearance checks on reloaded mesh samples, not street compliance tests."""
from sweep9 import *
from scipy.interpolate import CubicSpline
from surfacing9 import marking_plan
def polygons_on_top(k,d):
    p=sh.polygons(d[k][d[k+'__tri'],:2].astype(float))
    try:
        g=sh.coverage_union_all(p)
        if g.is_valid:return g
    except sh.errors.GEOSException:pass
    return sh.union_all(p)
def portal(actual):
    gate=np.load(TEMP9/'gate_meshes.npz')
    # All evaluated gate elements overlapping a 0.20 to 2.32 m high clearance.
    obstacles={}
    for k in gate:
        t=gate[k]
        obstacles[k]=sh.union_all(sh.convex_hull(sh.multipoints(t[:,:,:2])))
    obs=merge([c.buffer(.002)for k,c in obstacles.items()if k!='closed'])
    zone=merge([actual,apron]).intersection(box(236,-250,270,-200))
    sh.prepare(zone)
    out={}
    for side,sign,knots in [
       ('west',-1,[(-247,245.43),(-235,245.78),(-230,245.96),(-225,246.06),(-217,245.91),(-208,245.80)]),
       ('east',1,[(-247,261.12),(-235,261.54),(-231,261.58),(-228,261.14),(-222,259.66),(-217,259.39),(-208,259.47)])]:
        s,x=np.array(knots).T
        y=np.linspace(-242.15,-210.8,320)[::sign]
        f=CubicSpline(s,x)
        p=np.column_stack([f(y),y])
        u=sign*np.column_stack([f(y,1),np.ones(len(y))]);u/=np.linalg.norm(u,axis=1)[:,None]
        body=boxes(p-u*1.30,u)
        area=sh.union_all(body)
        min_distance=float(area.distance(obs))
        inc=sh.intersects(obs,body)
        closed=sh.intersects(obstacles['closed'],body)
        gaps=area.difference(zone)
        clear=sh.covers(zone.buffer(.003),body)
        seg=np.linalg.norm(np.diff(p,axis=0),axis=1)
        curvature=abs(f(y,2))/(1+f(y,1)**2)**1.5
        out[side]=dict(stations=len(body),length=seg.sum(),spacing=seg.max(),blocked=int(inc.sum()),
            with_closed_west=int(closed.sum()),low_clearance=min_distance,uncovered_over_3mm=int((~clear).sum()),
            uncovered_area=gaps.area,smallest_turn_radius=1./curvature.max(),controls=knots)
        log('gate test',side,out[side])
    save(OUT/'gate_sweep.json',out)
    return out
def markings():
    pts=read(OUT/'treatments.json')
    skin=np.load(TEMP9/'surfacing.npz')
    painted={k:polygons_on_top(k,skin) for k in ['Env_Road_Crosswalks','P09_Paving_Inlays','P09_Stone_Joints','P09_Entry_Arrows','P09_Drain_Frames']}
    old=shapes['P07_D04_Crossing']
    target=merge([yellow,old])
    m,groups=marking_plan()
    result={}
    for k,g in groups.items():
        traffic=pts['details'][k]
        body=painted['Env_Road_Crosswalks' if traffic['style']=='zebra' else 'P09_Paving_Inlays']
        result[k]=dict(covered=g.intersection(body).area/g.area,old_crossing_and_humps_m=g.distance(target),overlap=g.intersection(target).area,hidden_by_paving=body.intersection(g).intersection(paving).area)
    tests=dict(min_coverage=min(x['covered'] for x in result.values()),min_sep=min(x['old_crossing_and_humps_m']for x in result.values()),
        old_conflicts=[k for k,d in result.items() if d['overlap']>.001],hidden=[k for k,d in result.items()if d['hidden_by_paving']>.001],
        grate_conflicts=painted['P09_Drain_Frames'].intersection(merge([target]+[v for k,v in painted.items() if k!='P09_Drain_Frames'])).area)
    log('crossings',tests);save(OUT/'paint_checks.json',dict(**tests,position=result))
def runall():
    check=read(OUT/('drive_'+sys.argv[1]+'.json'))
    audit=read(OUT/('audit_'+sys.argv[1]+'.json'))
    assert check['sha256']==audit['sha256']
    t=np.load(TEMP9/'pave9.npz')
    extra=polygons_on_top('P09_Road_Returns',t)
    joint=polygons_on_top('P09_Road_ApronJoint',t)
    actual=merge([decks,extra,joint])
    out=portal(actual)
    markings()
    run(actual)
    sweep=read(OUT/'sweep.json')
    comp=lambda d:len(parts(merge([d,apron]).buffer(.02),minarea=.3))
    before=comp(decks);after=comp(actual)
    centers=[]
    for k,(l,w,*rest)in streets.items():
        missing=l.difference(merge([actual,apron]).buffer(.02)).length
        centers.append(dict(id=k,metres=l.length,width=w,uncovered_m=missing))
    remaining=[k for k in centers if k['uncovered_m']>.0001]
    log('components 20 mm',before,after,'uncovered',remaining,'area',extra.area)
    save(OUT/'network.json',dict(sha256=check['sha256'],local_metres=sum(l.length for l in lanes.values()),
        total_metres=sum(x['metres']for x in centers),centre_lines=centers,components_before=before,components_after=after,
        allowance_m=.02,uncovered=remaining,corners_m2=extra.area,apron_joint_m2=joint.area,sweep=sweep['passes'],gate=out))
if __name__=='__main__':runall()
