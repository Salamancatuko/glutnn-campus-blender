"""Phase 10. Source is the verified P09 milestone. Work in a separate temporary directory."""
from pathlib import Path
import os,sys,json,datetime,tempfile,shutil,hashlib,math,re
import numpy as np
S=Path(__file__).resolve().parent
M=S.parents[1];R=M.parent;W=R/'開發文檔';O=M/'renders/phase10';P=M/'renders/phase09'
T=Path(tempfile.gettempdir())/'campus10_1e484595'
A=M/'backups/phase10';START=A/'00_before_campus'
S9=S.parent/'phase09';reference=R/'素材/references'
base=M/'campus_phase09_roads.blend';master=M/'campus_final_master.blend';dest=M/'campus_phase10_landmarks.blend'
ORI='1e484595078146c89eaaae013cb61bf61fcea460690539ac2f58ffc1588fe0ad'
sys.path[1:1]=map(str,[S,S9,S.parent/'phase08',S.parent/'phase07',S.parent])
def sha(p):
    with Path(p).open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def read(p):return Path(p).read_text(encoding='utf-8-sig')
def js(p):return json.loads(read(p))
def save(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    q=p.with_suffix(p.suffix+'.writing')
    q.write_text(json.dumps(v,ensure_ascii=False,indent=2,default=lambda x:x.tolist())+'\n',encoding='utf8')
    os.replace(q,p)
def stamp():return datetime.datetime.now().isoformat(timespec='seconds')
def args():return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
def say(*a):print(*a,flush=True)
def protected():
    assert sha(base)==sha(START/master.name)==ORI
def require(p,expected=ORI):assert sha(p)==expected,str(p)
def candidate(tag):
    if tag=='master':return master
    if tag=='delivery':return dest
    if tag=='base':return base
    assert re.fullmatch('g[0-9][0-9]',tag)
    return T/(tag+'.blend')
