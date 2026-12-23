"""End-to-end local validation. Call after publishing and generating figures."""
from release import *
import re, ast
def check():
    digest=approval()
    assert digest==sha(master)==read(D/'published.json')['sha256']==read(docs/'footprints_phase07.json')['phase07']['blend_sha256']
    a,b=[read(D/f'readback_{kind}.json') for kind in ('delivery','master')]
    for k in a:
        if k!='file':assert b[k]==a[k],k
    rim=a['verified_perimeter']
    assert rim['delta_sha256']==sha(D/'perimeter_edits.npz')
    assert rim['paired_edges']==876 and rim['final_gap_max_m']==0
    assert (D/'edge_final.txt').read_text(encoding='utf-8-sig').count('SKY')==0
    source=sha(M/'campus_phase0661_pond_fixed.blend')
    manifest=read(D/'render_manifest.json')
    assert len(manifest)==21
    images={}
    for k,r in manifest.items():
        p=D/(k+'.png')
        assert r['blend']==(source if k.startswith('compare_old/') else digest)
        assert r['sha256']==sha(p)
        with Image.open(p) as im:
            im.load()
            assert list(im.size)==r['resolution']
        images[k]=r['sha256']
    refs=list(D.glob('pano/*/pano_diff.json'))
    assert len(refs)==10
    for f in refs:
        q=read(f)
        assert q['sha256']==digest and Path(q['ref_crop']).exists()
        p=f.with_suffix('.png')
        with Image.open(p) as im:im.verify()
        images[str(p.relative_to(D))]=sha(p)
    for k in ['grade_delta.png','detail_review.jpg','before_after.jpg','showcase.jpg','panorama_review.jpg','sat/delivery/sat_diff.png']:
        with Image.open(D/k) as im:im.verify()
        images[k]=sha(D/k)
    links=[]
    for k in ['07_全校地形與動線優化.md','errata_720yun.md','refine_log.md']:
        md=(docs/k).read_text(encoding='utf-8-sig')
        if k=='errata_720yun.md':md=md.split('## 階段 7　地形與動線覆核')[-1]
        else:
            assert digest in md
            if k=='refine_log.md':md='\n'.join(s for s in md.splitlines() if 'P07 ' in s)
        links.extend(docs/p for p in re.findall(r'\]\(([^)]+)\)',md))
    page=(D/'compare.html').read_text(encoding='utf-8')
    assert digest[:12] in page
    links.extend(D/p for p in re.findall(r'(?:src|href)="([^"]+)"',page))
    for p in links:
        if p.resolve()!=(D/'delivery_check.json').resolve():assert p.exists(),p
    for p in list(S.glob('*.py'))+[S.parent/'buildings/b02a_library.py']:ast.parse(p.read_text(encoding='utf-8-sig'),str(p))
    backups=read(D/'backups_verified.json')
    assert len(backups['backups'])==10 and backups['all_verified']
    summary=dict(tested_at=stamp(),sha256=digest,backup_files=sum(g['count'] for g in backups['backups']),checked_links=len(links),frames=len(manifest),pano=len(refs),perimeter=rim['paired_edges'],materials=a['material_count'],packed_images=a['packed_images'],images=images)
    dump(D/'delivery_check.json',summary)
    assert all(p.exists() for p in links)
    print({k:v for k,v in summary.items() if k!='images'})
if __name__=='__main__':check()
