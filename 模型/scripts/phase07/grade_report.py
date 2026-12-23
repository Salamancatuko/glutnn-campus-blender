"""Sample the checked TIN independently and compare the original and final triangulated grades."""
from measure import *
from pathlib import Path
import csv,hashlib
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
data=np.load(D/'terrain_delivery.npz')
h=sampler(data[ter],data[ter+'__tri'])
report={}
base_len=above=0;old_max=0.
for k in list(cols)[:5]:
    rows=np.concatenate([np.column_stack(roadslope(p)[:2]) for p in strips(k)])
    base_len+=rows[:,0].sum()
    above+=rows[abs(rows[:,1])>.15,0].sum()
    old_max=max(old_max,np.abs(rows[:,1]).max())
old={'length_m':base_len,'over_15_m':above,'max_grade':old_max}
d=read(D/'terrain_metrics.json')
ref=read(R/'素材/references/terrain_dem.json')
xg,yg=np.meshgrid(np.arange(-585.,735.1,5.),np.arange(-390.,480.1,5.))
zg=h(xg,yg).filled(np.nan)
assert np.isfinite(zg).all()
np.savez_compressed(D/'grade_phase07_5m.npz',x_m=xg[0],y_m=yg[:,0],z_ground_m=zg,z_original_m=z0,delta_m=zg-z0)
raw=R/'素材/references/terrain_dem.json'
fp=R/'開發文檔/footprints.json'
src=read(M/'backups/phase07/00_before_survey/checksums.json')
for item in [raw,fp]:
    assert sha(item).lower()==next(f['sha256'] for f in src['files'] if Path(f['file']).name==item.name).lower()
zmax=max(d[k]['quantiles'][-1] for k in list(cols)[:5])
assert zmax<.15 and d['profiles']['over_15']==0
report.update(roads_old=old,roads_new=d['profiles'],road_surface_max_grade=zmax,source_dem_sha256=sha(raw),source_step_m=ref['step_m'],
   original_footprints_sha256=sha(fp),ground_cell_count=zg.size,raw_height_samples=len(ref['xs'])*len(ref['ys']))
# Platforms must leave a clear approach. Sample the sport footprints at sub-grid spacing.
site_checks={}
for k,p,z in [*[(k,g,z) for k,(g,z) in panels.items()],('track',oval,3.10)]:
    xx,yy,uu,vv=p.bounds
    x,y=np.meshgrid(np.arange(xx,uu,.44),np.arange(yy,vv,.44))
    keep=sh.contains_xy(p.buffer(-.12),x,y)
    x,y=x[keep],y[keep]
    real=h(x,y)
    original=bilinear(x,y)
    site_checks[k]=dict(points=len(x),expected=z,new_range=[float(real.min()),float(real.max())],old_range=[float(original.min()),float(original.max())])
    print(k,site_checks[k])
report['platforms']=site_checks
# Sample center and two edges of each flight at 10 cm intervals, counting ground breakthroughs.
results={}
for f in read(D/'flight_data.json'):
    w=f['width']
    y0,y1,n,c,l=f['y0'],f['y1'],f['n'],f['count'],f['landing']
    dY=(y1-y0-(c-1)*l)/c;dZ=(f['z1']-f['z0'])/c
    xx,yy=np.meshgrid(f['x']+np.linspace(-w/2+.025,w/2-.025,13),np.arange(y0+.012,y1,.064))
    j=np.floor((yy-y0)/(dY+l))
    ty=np.clip((yy-y0-j*(dY+l))/dY,0,1)
    top=f['z0']+dZ*(j+np.ceil(n*ty)/n)
    if f['axis']=='W':xx,yy=-yy,xx
    if f['axis']=='E':xx,yy=yy,-xx
    delta=h(xx,yy)-top
    results[f['name']]=dict(samples=int(xx.size),peak_z_minus_tread_m=float(delta.max()),protrusions=int((delta>.002).sum()),risers=n*c,rise_m=dZ/n,tread_m=dY/n)
report.update(stairs=results,total_tread_tests=sum(r['samples'] for r in results.values()),protrusions=sum(r['protrusions'] for r in results.values()))
print('stairs',report['total_tread_tests'],report['protrusions'],[(k,round(v['peak_z_minus_tread_m'],2)) for k,v in results.items() if v['protrusions']])
print('roads',old,report['roads_new'],zmax)
dump(D/'grade_report.json',report)
