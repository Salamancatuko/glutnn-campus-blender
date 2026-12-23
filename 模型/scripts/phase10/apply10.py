"""Always rebuild cumulatively from an immutable independent P09 file. Do not change the open UI."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit10 import *
from stage import sign as signature
def apply(tag,steps):
    protected();require(B.filepath)
    savepath=candidate(tag)
    assert savepath.parent==T and not savepath.exists()
    before=signature();assert len(before['materials'])==77
    assert not [o.name for o in B.objects if o.name.startswith('P10_')]
    extras()
    out={}
    for name in steps:
        build=__import__(name+'10')
        out[name]=build.make()
        C.view_layer.update()
        say(name,'ready',len(B.objects))
    after=signature()
    assert sorted(set(after['materials'])-set(before['materials']))==['P10_Botanical','P10_Enamel']
    assert all(after[k]==v for k,v in before.items() if k not in ('materials','lights'))
    lamps=['P10_Huizhi_Flood'] if 'terrace' in steps else []
    assert after['lights']==sorted(before['lights']+lamps)
    assert len(B.materials)==79 and not any(re.search(r'\.\d{3}$',m.name)for m in B.materials)
    scene['campus_revision']=dest.stem
    scene['P10_source']=ORI
    scene['P10_album']='https://nnfx.glut.edu.cn/fxgaikuang/xyfg.htm'
    scene['P10_note']='Civic landmarks fitted to the existing P09 campus. Dimensions inferred from photographs.'
    C.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(savepath),compress=True,relative_remap=False,copy=True)
    e=dict(source=ORI,sha256=sha(savepath),bytes=savepath.stat().st_size,time=stamp(),objects=len(B.objects),
        stage=tag,materials=len(B.materials),details=out)
    save(T/(tag+'_receipt.json'),e)
    say('draft',tag,e['bytes'],e['sha256'])
if __name__=='__main__':
    tag,*steps=args()
    apply(tag,steps or ["eye","cube","pavilion","training","gardens","facades","library","park","residences","waterside","terrace","book","avenue","court"])