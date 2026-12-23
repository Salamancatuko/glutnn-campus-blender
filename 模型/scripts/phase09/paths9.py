"""Campus circulation, local survey/control, fixed stage 8 source."""
import tempfile, shutil
from pathlib import Path
import hashlib,json,sys,os,datetime
import numpy as np
S=Path(__file__).resolve().parent
R=S.parents[2];M=R/'模型';D=M/'renders/phase08';Q=M/'renders/phase07'
W=R/'開發文檔';Refs=R/'素材/references'

S9=S;PRE=D;OUT=M/'renders/phase09'
TEMP9=Path(tempfile.gettempdir())/'campus09_3b69257e'
TEMP9.mkdir(exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
ARCH=M/'backups/phase09'
master=M/'campus_final_master.blend';ORIG9=M/'campus_phase08_pedestrian.blend';DEST9=M/'campus_phase09_roads.blend'
BASE9='3b69257e70a75a8b6c5232af9cf5dc36cbbd2ed71ab30ad03d5491a509062df1'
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

sys.path[:0]=[str(S),str(S.parent/'phase08'),str(S.parent/'phase07'),str(S.parent)]
def protected():
    assert sha(ORIG9)==sha(ARCH/'00_before_roads'/master.name)==BASE9, 'Phase 8 base or backup mismatch'
