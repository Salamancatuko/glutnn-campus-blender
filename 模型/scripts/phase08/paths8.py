"""Phase 8 project paths, immutable source and local survey registries."""
from pathlib import Path
import hashlib,json,sys,os,datetime
import numpy as np
S=Path(__file__).resolve().parent
R=S.parents[2];M=R/'模型';D=M/'renders/phase08';Q=M/'renders/phase07'
W=R/'開發文檔';Refs=R/'素材/references'
H=M/'backups/phase08';master=M/'campus_final_master.blend';orig=M/'campus_phase07_optimized.blend';dest=M/'campus_phase08_pedestrian.blend'
SEED='0d375f5bcf12e6e261264aad4d34d811201a37156640825f0e5118d8d46967e6'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,data):
    p=Path(p);p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix(p.suffix+'.inprogress')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=lambda x:x.tolist()),encoding='utf8')
    os.replace(tmp,p)
def stamp():return datetime.datetime.now().isoformat(timespec='seconds')
def log(*s):print(*s,flush=True)
spec=read(W/'footprints_phase07.json');build={o['id'].split('_')[0]:o for o in spec['buildings']}
def args():return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
sys.path[:0]=[str(S),str(S.parent/'phase07'),str(S.parent)]
