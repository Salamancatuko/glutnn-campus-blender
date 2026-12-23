"""Rebuild Phase 06 from the locked Phase 05 master. Does not replace the user's working master."""
from pathlib import Path
import subprocess,sys,shutil
base=Path(__file__).resolve().parent
model=base.parent
common=base/'common'
blend=Path(sys.argv[1] if len(sys.argv)>1 else (shutil.which('blender') or r'G:\Steam\steamapps\common\Blender\blender.exe'))
def action(src,stage,*args):
    subprocess.run([str(blend),'-b',str(model/('campus_phase'+src+'.blend')),'--disable-autoexec','--python-exit-code','1','-P',str(base/'phase06.py'),'--',stage,*args],check=True)
def compare(stage):
    subprocess.run(['uv','run','--with','pillow','python',str(common/'compare06.py'),stage],check=True)
if __name__=='__main__':
    subprocess.run(['uv','run','--with','requests','python',str(common/'fetch_polyhaven.py'),'download'],check=True)
    assets=model.parent/'素材/assets/polyhaven'
    for key in ['kloofendal_38d_partly_cloudy_puresky','qwantani_dusk_2_puresky','island_tree_01','tree_small_02','shrub_01','grass_medium_01','shrub_03','rock_moss_set_01']:
        if not (assets/key/'verified.txt').exists():raise RuntimeError('Asset missing: '+key)
    src='05_final_master'
    for i in range(1,6):
        stage='M'+str(i)
        ids={1:'13468',2:'1234568',3:'134568',4:'134568',5:'12345678'}[i]
        action(src,stage,*ids)
        src='06_'+stage
        if i==4:action(src,'match')
        if i==5:action(src,'polish','3','6','8')
        compare(stage)
    action(src,'qa')
    action(src,'release')
    action('06_photoreal','qa')
    action('06_photoreal','final')
    compare('final')
    subprocess.run(['uv','run','--with','pillow','python',str(common/'showcase06.py')],check=True)
