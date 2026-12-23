"""Verify the whole common straight edge, including knots on both meshes.
Use upper faces extracted from the reloaded file by cover9. Record actual
grade changes and clearance to the underside of the adjacent stair."""
from cover9 import *
import shapely as sh
def run_check():
    n=np.load(TEMP9/'faces_cover9.npz')
    k='P09_Walk_West';landing='P08_Floor_Lower_C14'
    ground=read(OUT/'ground_clearance.json')
    digest=str(n['sha'])
    assert ground['sha256']==digest==read(OUT/'c14_camera_check.json')['sha256']
    def edge(key):
        v=n[key].reshape(-1,3)
        m=(abs(v[:,0]+93.19)<.0002)&(v[:,1]>155.999)&(v[:,1]<156.421)
        values=np.unique(v[m,1:],axis=0)
        assert values.shape[0]>=6
        return values
    u,v=edge(k),edge(landing)
    breaks=np.union1d(u[:,0],v[:,0])
    err=np.interp(breaks,*u.T)-np.interp(breaks,*v.T)
    assert abs(err).max()<.0012
    survey=np.load(TEMP9/'survey.npz')
    b=survey['P08_Stair_C14']
    ids=b[(abs(b[:,0]+93.16)<.001)&(b[:,1]<157.9)]
    low=np.array([[ids[0,0],y,ids[ids[:,1]==y,2].min()]for y in np.unique(ids[:,1])])
    g=n['ground']
    d=(abs(g[:,:,0]+93.4)<2)&(abs(g[:,:,1]-156.5)<2)
    t=g[d.any(1)]
    i,j=sh.STRtree(sh.polygons(t[:,:,:2])).query(sh.points(low[:,:2]),predicate='intersects')
    assert np.unique(i).size==len(low)
    below=height(t[j],low[i,:2])-low[i,2]
    assert np.min(below)>.007
    base=survey['Campus_Terrain_Graded']
    stage=np.load(TEMP9/'ground.npz')['v']
    assert np.array_equal(base[:,:2],stage[:len(base),:2])
    changed=int(np.sum(abs(base[:,2]-stage[:len(base),2])>1.e-5))
    p=read(OUT/'pavements.json')
    op=read(OUT/'c14_level.json')
    report=dict(sha256=digest,corner_adjustment=op,straight_edge_m=breaks[-1]-breaks[0],
        elevation_difference_m=[dict(y=y,delta=delta)for y,delta in zip(breaks,err)],
        max_seam_m=max(abs(err)),checked_stair_supports=len(low),
        minimum_stair_embedment_m=below.min(),minimum_soil_gap_landing_m=ground['detail'][landing]['min_gap_m'],
        minimum_soil_gap_west_m=ground['detail'][k]['min_gap_m'],original_grade_vertices=len(base),
        changed_original_z=changed,steep_over_25_m2=sum(group['over25']for group in p['additions'].values()))
    save(OUT/'c14_verification.json',report)
    log('C14 edge, supports, terrain',max(abs(err)),below.min(),changed,report['steep_over_25_m2'])
if __name__=='__main__':run_check()
