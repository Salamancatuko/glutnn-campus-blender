"""Tie together the independent checks and staged blend digest. No modelling here."""
from mechanics9 import *
from tin9 import *
def margins():
    info=read(OUT/'landscape.json')
    p=info['props'];inst=np.load(TEMP9/'plants9.npz')
    starts=[];names=[]
    for name,pts in inst.items():
        starts.extend(pts[:,:2]);names.extend([name]*len(pts))
    for k,prior in props.items():
        starts.append(p.get(k,prior)[:2]);names.append(k)
    active=read_shapes('active')
    t=np.load(TEMP9/'pave9.npz')
    for k in ['P09_Road_ApronJoint','P09_Road_Returns','Env_Road_SidewalkCurbs']:
        active[k]=polygons_on_top(k,t)
    # Check the footprints of the actual verge blocks, including the mitres.
    curb=np.load(TEMP9/'verge.npz')['v'].reshape(-1,12,3)
    stones=sh.polygons(curb[:,[0,1,7,6],:2])
    assert sh.is_valid(stones).all()
    active['kerb']=sh.union_all(stones)
    issues={}
    for k,g in active.items():
        ids=np.flatnonzero(inside(g,np.asarray(starts)))
        if len(ids):issues[k]=[(names[j],starts[j])for j in ids[:6]]
    log('ground mask',len(starts),'hits',issues)
    assert not issues
    # After repotting no sampled underside of an adjacent original street tree
    # should remain visible on the downhill side of a verge.
    roots=read(OUT/'root_fit.json')
    current=read(OUT/'landscape.json')['props']
    for key in roots['changes']:
        assert key in current
    feet=np.load(TEMP9/'root_rings.npz')
    compare=np.vstack([feet[k]+np.asarray(current[k]).astype('f') for k in roots['changes']])
    free=height9(compare[:,:2].astype(float))-compare[:,2]
    assert free.min()>.011
    return dict(sets=list(active),points=len(starts),instances=sum(len(v)for v in inst.values()),props=len(props),
      origins_on_pavement=issues,root_sample_count=len(free),root_min_cover=float(free.min()),registered_roots=roots['changed'])
def walks_summary(tag):
    before=read(TEMP9/'paths_compare.json')
    after=read(TEMP9/('paths_'+tag+'.json'))
    assert before['paths']==after['paths'] and before['sha256']==BASE9
    def extract(which):
        return dict(sha256=which['sha256'],original=which['original'],new=which['new'],samples=sum(v['samples']for v in which['reports'].values()),
            metres=sum(v['m']for v in which['reports'].values()),issues=len(which['issues']),
            issue_points={c:sum(len(v[c])for v in which['reports'].values()) for c in ['gaps','jumps','low']},
            routes={k:{j:len(v[j])for j in ('gaps','jumps','low')}for k,v in which['reports'].items()if k in which['issues']})
    rec=dict(before=extract(before),after=extract(after))
    assert rec['after']['issues']==0 and len(after['paths'])==169
    groups=Counter(k[:2]for k in after['paths']if k not in walks)
    assert groups['X_']==39 and sum(groups.values())==85
    rec['new_groups']=dict(groups)
    save(OUT/'paths_after.json',after);save(OUT/'walk_comparison.json',rec)
    return rec
def check(tag,collision=True):
    protected()
    doc=read(TEMP9/(tag+'_receipt.json'))
    artifact=TEMP9/(tag+'.blend');digest=sha(artifact)
    assert digest==doc['sha256']
    for k,d in doc['geometry'].items():assert sha(TEMP9/k)==d,k
    audit=read(OUT/('audit_'+tag+'.json'));roads=read(OUT/('drive_'+tag+'.json'))
    net=read(OUT/'network.json');paint=read(OUT/'paint_checks.json');sweep=read(OUT/'sweep.json')
    reg=walks_summary(tag)
    assert digest==audit['sha256']==roads['sha256']==net['sha256']==reg['after']['sha256']
    assert net['components_after']==1 and not net['uncovered']
    assert not roads['gaps'] and not roads['jumps']
    assert sweep['source']=='meshes' and sweep['passes']['can_after']==sweep['total']
    assert all(v['blocked']==v['uncovered_over_3mm']==0 and v['low_clearance']>1. for v in net['gate'].values())
    assert net['gate']['west']['with_closed_west']>0
    assert paint['min_coverage']>.999 and not paint['old_conflicts'] and not paint['hidden'] and paint['grate_conflicts']<.001
    assert not audit['duplicates'] and audit['clean'] and len(audit['closed_decks'])==8 and all(audit['registry'].values())
    masks=margins()
    save(OUT/'footprints_test.json',dict(sha256=digest,**masks))
    if not collision:return
    plants=read(OUT/('collisions_'+tag+'.json'))
    assert plants['sha256']==digest and not plants['origin_violations']and not plants['overlaps']
    # A GN source point need not produce a visible instance. Check both
    # populations against their own phase 8 baselines, group for group.
    baseline=read(PRE/'collisions_final.json')
    assert baseline['sha256']==BASE9 and plants['instances']==baseline['instances']
    assert plants['plants']==baseline['plants']==45480
    original=np.load(PRE/'plant_fit.npz')
    fitted=np.load(TEMP9/'plants9.npz')
    assert {k:len(v)for k,v in original.items()}=={k:len(v)for k,v in fitted.items()}
    assert sum(len(v)for v in original.values())==masks['instances']==43840
    assert sum(plants['instances'].values())==43799
    assert plants['buildings']>=151
    rec=dict(sha256=digest,source=BASE9,stage=tag,passed=stamp(),walks=169,walk_samples=reg['after']['samples'],
        driving_lines=roads['total'],drive_samples=roads['samples'],terminals=len(roads['terminal_inset_samples']),
        gate_openings=audit['south_gate'],zebra=22,inlay=17,road_union=net['components_after'],turns=net['sweep'],
        retained_original_road_vertices=sum(audit['original_road_vertices'].values()),
        adjusted_tree_roots=masks['registered_roots'],objects=doc['objects'],materials=audit['materials'],packed=audit['packed'],
        architecture_checks=plants['buildings'],plants=plants['plants'],plant_pairs=plants['broadphase'],
        plant_source_points=masks['instances'],evaluated_instances=sum(plants['instances'].values()),plant_counts_match_phase08=True)
    save(OUT/'accepted.json',rec);log('accepted',digest,rec['walk_samples'],rec['drive_samples'])
if __name__=='__main__':check(sys.argv[1],'--no-leaves'not in sys.argv)
