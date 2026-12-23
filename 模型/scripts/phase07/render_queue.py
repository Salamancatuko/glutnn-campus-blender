"""One foreground batch, restartable by verified file digests. No scheduling or GPU takeover."""
from pathlib import Path
from PIL import Image
import subprocess,json,sys,hashlib,datetime,time,os
S=Path(__file__).resolve().parent
model=S.parents[1];D=model/'renders/phase07'
binary=Path(os.environ.get('BLENDER_EXE','G:/Steam/steamapps/common/Blender/blender.exe'))
seed=model/'campus_phase07_optimized.blend'
baseline=model/'campus_phase0661_pond_fixed.blend'
manifest=D/'render_manifest.json'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,items):
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(items,indent=2,ensure_ascii=False),encoding='utf-8');os.replace(tmp,p)
def choose_device():
    try:
        result=subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True,creationflags=0x08000000)
        if int(result.splitlines()[0])>=6700:return 'gpu'
    except Exception:pass
    return 'cpu'
def log(*a):print(datetime.datetime.now().isoformat(timespec='seconds'),*a,flush=True)
def valid(path,shape):
    with Image.open(path) as im:
        im.load();return im.size==shape and im.mode in ('RGB','RGBA') and max(j-i for i,j in im.getextrema()[:3])>24
def run():
    assert sha(seed)==read(D/'readback_delivery.json')['sha256']
    records=read(manifest) if manifest.exists() else {}
    jobs=[]
    def add(tag,kind,src,w,s,keys):
        for k in keys.split():jobs.append((tag,kind,src,w,s,k))
    if 'detail' in sys.argv or len(sys.argv)==1:
        add('detail','view',seed,1440,48,'south_stands pond_detail steps court_close pond_detail_dusk')
    if 'comparison' in sys.argv or len(sys.argv)==1:
        add('compare_old','view',baseline,1088,24,'steps courts stadium pond_detail')
        add('compare_new','view',seed,1088,24,'steps courts stadium pond_detail')
    if 'final' in sys.argv or len(sys.argv)==1:
        add('final','final',seed,1920,128,'03 05 06 04 01 02 07 08')
    hashes={p:sha(p) for p in (seed,baseline)}
    for tag,kind,src,w,s,k in jobs:
        p=D/tag/(k+'.png');name=f'{tag}/{k}'
        size=(w,round(w*9/16))
        rec=records.get(name,{})
        if p.exists() and rec.get('blend')==hashes[src] and rec.get('sha256')==sha(p) and rec.get('samples')==s and valid(p,size):
            log('verified',name);continue
        assert sha(src)==hashes[src]
        device=choose_device()
        for trial in range(2):
            start=time.monotonic()
            log('begin',name,device,w,s)
            logfile=D/(tag+'_'+k+'.log')
            cmd=[str(binary),'--background','--factory-startup','--disable-autoexec',str(src),'--threads','11','--python-exit-code','1','-P',str(S/'pictures.py'),'--',tag,kind,device,str(s),str(w),k]
            with logfile.open('wb') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=0x08000000)
            if r.returncode==0 and p.exists() and valid(p,size):
                records[name]=dict(blend=hashes[src],sha256=sha(p),device=device,samples=s,resolution=size,elapsed_s=round(time.monotonic()-start,1))
                write(manifest,records);log('saved',name,records[name]['elapsed_s']);break
            log('retry on CPU',name,r.returncode);device='cpu'
        else:raise RuntimeError(name)
    log('verified jobs',len(jobs))
if __name__=='__main__':run()
