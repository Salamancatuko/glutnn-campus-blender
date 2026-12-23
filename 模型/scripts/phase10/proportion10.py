"""Estimate projection of 14 cells from the eight clearly visible spheres on gallery image 06.
The axes are constrained to be orthogonal. The body diagonal is vertical.
Only ratios are observable. 8.60 m is the existing Blender plaza step radius.
"""
from paths10 import *
from scipy.optimize import least_squares,brentq
ix=np.array([(x,y,z)for x in (-1,0,1)for y in (-1,0,1)for z in (-1,0,1)if (x+y+z)%2])
# Reading window of the official 4175 by 2616 photograph, downsampled to 880 by 875.
spheres={(-1,-1,-1):(166,497),(-1,-1,1):(264,280),(-1,1,1):(398,167),
         (0,-1,0):(337,489),(0,0,1):(463,308),(1,-1,-1):(406,660),
         (1,-1,1):(535,474),(1,1,1):(641,331)}
m0=np.array([[2,1,1],[0,1,-1],[-1,1,1]],float)
m0/=np.linalg.norm(m0,axis=1)[:,None]
def project(indices,x):
    a,p,b,c,s,d=x
    ca,sa=math.cos(a),math.sin(a)
    cp,sp=math.cos(p),math.sin(p)
    q0=indices@m0.T
    u,v,z=q0.T
    i=ca*u-sa*v;j=sa*u+ca*v
    return np.c_[i,sp*j-cp*z]*s/(1+(cp*j+sp*z)*d)[:,None]+np.array([b,c])
def cost(x):return (project(np.array(list(spheres)),x)-np.array(list(spheres.values()))).ravel()
if __name__=='__main__':
    fit=least_squares(cost,[0,.15,403,413,143,.097],bounds=([-.35,-.14,320,340,80,.001],[.35,.4,480,500,210,.22]))
    p=fit.x
    err=np.linalg.norm(cost(p).reshape(-1,2),axis=1)
    # At half ascension the original radius falls between the lowest and highest treads.
    # Same resampling factor as the reading window. Use the full photograph for width.
    span=.742*880/(.69-.336)
    ang=np.linspace(0,2*math.pi,1025)
    def residual(size):
        r=8.6/size
        xyz=np.c_[r*np.cos(ang),r*np.sin(ang),np.full_like(ang,-2.54)]
        return np.ptp(project(xyz@m0,p)[:,0])-span
    cell=brentq(residual,1.10,2.75)
    data=dict(source='06',window=[.336,.18,.69,.742],target_width=880,
        observed=[dict(index=list(k),xy=list(v))for k,v in spheres.items()],camera_model='constrained perspective, body diagonal held upright',
        yaw_degrees=math.degrees(p[0]),pitch_degrees=math.degrees(p[1]),mean_error_px=err.mean(),worst_error_px=err.max(),
        fitted_scale_pixels=p[4],stair_width_fraction=.742,plaza_assumption_m=17.2,estimated_cell_m=cell,adopted_cell_m=round(cell/.02)*.02,
        index=ix.tolist(),observed_and_inferred_projection=project(ix,p),frame=m0)
    save(O/'cube_fit.json',data)
    say({k:round(float(data[k]),4) for k in ('yaw_degrees','pitch_degrees','mean_error_px','worst_error_px','fitted_scale_pixels','estimated_cell_m','adopted_cell_m')})