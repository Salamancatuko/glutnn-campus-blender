"""Conservative clip-plane check for the last C14 correction.
Boxes include adjacent triangles. This only excludes views where the box
is entirely behind a frustum plane. Even partly occluded views are kept."""
from pathlib import Path
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from stage import B,C,V
from common import final_lighting as fl
def check():
    scene=C.scene
    assert scene['P09_corner']==sha(OUT/'c14_level.json')
    scene.render.resolution_x=1920;scene.render.resolution_y=1080
    cam=B.objects.new('ReviewCam',B.cameras.new('ReviewCam'));scene.collection.objects.link(cam)
    cam.data.clip_start=.1;cam.data.clip_end=5000.
    ref=read(OUT/'viewspec.json')
    cat=read(S9/'catalog9.json')
    box=[[-98,-90],[153,160],[13,18.5]]
    points=np.array([[*x,1]for x in itertools.product(*box)])
    result={}
    def test(ob):
        C.view_layer.update()
        m=np.array(ob.calc_matrix_camera(C.evaluated_depsgraph_get(),x=1920,y=1080)@ob.matrix_world.inverted())
        c=points@m.T
        return not any(np.all(j*c[:,i]>c[:,3])for j in (-1,1)for i in range(3))
    for row in cat['pairs']:
        pos,q,mm=ref[row['key']]
        cam.location=pos;cam.rotation_euler=(V(q)-V(pos)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=mm
        result[row['key']]=test(cam)
    show={}
    for i in range(1,9):
        key=fl.SHOWCASE_SPECS[{7:0,8:2}.get(i,i-1)][0]
        show['%02d'%i]=test(B.objects[key])
    info=dict(sha256=sha(B.filepath),bounds_xyz=box,comparisons=result,showcase=show)
    save(OUT/'c14_camera_check.json',info)
    log('affected',[k for k,v in result.items()if v],[k for k,v in show.items()if v])
if __name__=='__main__':check()
