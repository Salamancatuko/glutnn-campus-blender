"""Re-read the eight backup manifests, the saved model's checks and both route results."""
from paths8 import *
import csv
def verify_backups():
    groups={}
    for g in sorted(H.iterdir()):
        if not (g/'checksums.json').is_file():continue
        main=read(g/'checksums.json')
        table={g/f['file']:f['sha256'].lower() for f in main['files']}
        for sub in ['input','data']:
            reg=g/sub/'checksums.json'
            if not reg.exists():continue
            p=read(reg)
            if isinstance(p,dict):table.update({reg.parent/k:v.lower() for k,v in p.items()})
            else:table.update({reg.parent/Path(r['Path']).name:r['Hash'].lower() for r in p})
        for p,h in table.items():assert p.is_file() and sha(p)==h,p
        groups[g.name]=dict(verified=len(table),model=main['original'].lower())
        log(g.name,len(table),'checked')
    assert groups['00_phase07_master']['model']==SEED and len(groups)>=8
    save(D/'backups_verified.json',dict(time=stamp(),total=sum(q['verified']for q in groups.values()),backups=groups))
    return groups
def summarize(d):
    reports=d['reports'];flags=['gaps','jumps','low']
    return dict(routes=len(reports),flagged=sum(any(row[k] for k in flags)for row in reports.values()),
                issues={k:dict(routes=sum(bool(row[k])for row in reports.values()),events=sum(len(row[k])for row in reports.values()))for k in flags},
                samples=sum(row['samples']for row in reports.values()),length_m=sum(row['m']for row in reports.values()),
                largest_jump=max(row['steps_max']for row in reports.values()))
def evidence():
    a=read(D/'route_original.json');b=read(D/'route_final.json');signature=sha(dest)
    assert a['sha256']==SEED==sha(orig)
    assert a['paths']==b['paths'] and b['sha256']==signature
    z=read(D/'steps_final.json');assert z['sha']==signature
    for key in ['audit_final','collisions_final','profile_final','solidify_review','surface_final']:
        assert read(D/f'{key}.json')['sha256']==signature,key
    geo=read(D/'surface_final.json')
    assert geo['above']==0 and geo['peak_m']<0 and geo['delta_pins_m']==0 and geo['cache']==sha(D/'annex.npz')
    col=read(D/'collisions_final.json');assert not col['overlaps'] and not col['origin_violations']
    reg=read(D/'audit_final.json')
    assert all(reg['registry'].values()) and reg['clean'] and not reg['duplicates'] and not reg['missing']
    assert reg['packed']==75 and reg['materials']==77 and reg['unchanged_origins']==31
    assert not any(s['up']for s in read(D/'solidify_review.json')['results'].values())
    stats=np.vstack([q['report']for q in z['samples'].values()])
    res=dict(before=summarize(a),after=summarize(b),phase07=SEED,phase08=signature,generated=stamp(),
           steps=dict(flights=len(z['samples']),probes=len(stats),first_min=float(min(stats[:,1])),first_max=float(max(stats[:,1])),
             largest_exit_delta=float(max(abs(stats[:,3])))))
    assert res['after']['flagged']==0 and len(a['paths'])>=84
    with (D/'walks.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['路線','長度 m','三線合計取樣數','取樣寬度 m','7 裸地點','7 高差突變','7 淨空事件','8 裸地點','8 高差突變','8 淨空事件','8 最大相鄰落差 m','起點 x','起點 y','終點 x','終點 y'])
        for k,v in b['paths'].items():
            r=b['reports'][k];u=a['reports'][k]
            assert r['samples']==u['samples'] and abs(r['m']-u['m'])<1.e-6
            w.writerow([k,round(r['m'],3),r['samples'],v['width'],*[len(t[q])for t in (u,r)for q in ('gaps','jumps','low')],r['steps_max'],*[round(i,4)for p in [v['points'][0],v['points'][-1]]for i in p]])
    save(D/'verification.json',res);log('verified',res)
if __name__=='__main__':
    verify_backups();evidence()