"""Keep an independent start file plus checksummed draft snapshots before larger edits."""
from paths10 import *
def initialize():
    require(base)
    if not (START/'receipt.json').exists():
        require(master)
        source=T/'start'
        rec=js(source/'receipt.json')
        assert rec['sha256']['模型/campus_final_master.blend']==ORI
        assert shutil.disk_usage(M).free>master.stat().st_size+128*2**20
        START.mkdir(parents=True,exist_ok=True)
        for f,h in rec['sha256'].items():
            orig=R/f
            require(orig,h);require(source/orig.name,h)
            p=START/orig.name
            if not p.exists():shutil.copy2(source/orig.name,p)
            require(p,h)
        assert not (START/master.name).samefile(master)
        save(START/'receipt.json',dict(rec,proof=stamp(),file_scope='Original paths relative to GUI, copies kept here by filename.'))
    for f,h in js(START/'receipt.json')['sha256'].items():require(START/Path(f).name,h)
    say('P09 master and five source receipts',ORI)
def snap(tag,note):
    initialize()
    src=candidate(tag)
    h=js(T/(tag+'_receipt.json'))['sha256']
    require(src,h)
    assert note.isascii() and re.fullmatch('[a-z_0-9]+',note)
    out=T/'revisions'/(tag+'_'+note)
    out.mkdir(parents=True,exist_ok=False)
    shutil.copy2(src,out/src.name)
    require(out/src.name,h)
    data={}
    for f in [T/(tag+'_receipt.json')]+[z for z in S.rglob('*') if z.is_file() and '__pycache__' not in z.parts]:
        pos=out/f.name if f.parent==T else out/'code'/f.relative_to(S)
        pos.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(f,pos);data[pos.relative_to(out).as_posix()]=sha(f);require(pos,sha(f))
    log=dict(tag=tag,file=src.name,sha256=h,created=stamp(),before=note,support=data)
    save(out/'snapshot.json',log)
    say(out.name,h)
def report():
    initialize()
    docs=[]
    for p in sorted((T/'revisions').glob('*/snapshot.json')):
        e=js(p)
        require(p.parent/e['file'],e['sha256'])
        for rel,h in e['support'].items(): require(p.parent/rel,h)
        docs.append(dict(e,directory=str(p.parent)))
    save(A/'checkpoints.json',dict(verified=stamp(),base=ORI,permanent='00_before_campus',staging=docs))
    say('Verified',len(docs),'drafts')
if __name__=='__main__':
    p=args()
    if p==['report']:report()
    elif len(p)==2:snap(*p)
    else:initialize()