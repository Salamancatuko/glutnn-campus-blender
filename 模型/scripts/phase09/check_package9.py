"""Read-only phase 9 receipt check, standard Python 3.11+, no staging files."""
import hashlib,json,re,sys,ast
from pathlib import Path
from urllib.parse import unquote
S=Path(__file__).resolve().parent
M=S.parents[1];R=M.parent;W=R/'開發文檔';O=M/'renders/phase09';B=M/'backups/phase09/00_before_roads'
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def data(k):return read(O/(k+'.json'))
def sha(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def check():
    if not __debug__:raise RuntimeError('Use Python without -O to keep the checks enabled.')
    p=data('published');a=data('accepted');s=p['sha256']
    base=p['source'];tag=a['stage']
    assert p['phase']=='09' and a['source']==base
    assert s==a['sha256']==sha(M/p['model']) and (M/p['model']).stat().st_size==p['bytes']
    assert base==sha(M/p['previous'])==sha(B/p['master'])
    assert not (M/p['model']).samefile(M/p['master'])
    master_matches=sha(M/p['master'])==s
    if not master_matches:
        print('The working master differs from the recorded P09 release.')
        if '--archive-only' not in sys.argv:raise ValueError('Master differs, check latest edits or use --archive-only to check historical assets.')
    receipt=read(B/'receipt.json')['sha256']
    for k,v in receipt.items():assert sha(B/k)==v,k
    for name in ['audit_master','audit_delivery','audit_'+tag,'drive_'+tag,'paths_after','collisions_'+tag,
                 'network','footprints_test','ground_clearance','preview_render_test',
                 'viewer_master','viewer_delivery','viewer_'+tag]:
        assert data(name)['sha256']==s,name
    for name in ['audit_master','audit_delivery']:
        d=data(name)
        assert all(d['registry'].values()) and all(p['asset_registry'].values()) and d['clean']
        assert not d['duplicates'] and not d['missing'] and d['objects']==p['objects']
        assert d['packed']==75 and d['materials']==77 and len(d['hdr'])==2
        assert d['unchanged_origins']==31 and d['gbays']==23 and d['lights']==245
        assert sum(d['original_road_vertices'].values())==a['retained_original_road_vertices']==57797
        assert all(q['same'] and not q['unsealed_edges'] for q in d['water'].values())
        assert d['original_dem']==sha(R/'素材/references/terrain_dem.json')
        assert len(d['closed_decks'])==8 and all(not q['open_edges'] for q in d['closed_decks'].values())
    ar=read(M/'renders/phase08/originals.json')
    assert len(ar)==d['checked_original_panos'] and all(sha(R/'素材/references'/k)==v['sha256'] for k,v in ar.items())
    path=data('paths_after')
    assert not path['issues'] and len(path['paths'])==len(path['reports'])==a['walks']==169
    assert all(not r['gaps'] and not r['jumps'] and not r['low'] for r in path['reports'].values())
    assert sum(r['samples'] for r in path['reports'].values())==p['walk_samples']==207396
    comp=data('walk_comparison')
    assert comp['before']['sha256']==base and comp['after']['sha256']==s
    assert comp['before']['issues']==73 and comp['after']['issues']==0
    drive=data('drive_'+tag);network=data('network');turns=data('sweep')
    assert not drive['gaps'] and not drive['jumps'] and drive['samples']==p['drive_samples']==83295
    assert drive['centerlines_sha256']==sha(O/'centerlines.json') and drive['total']==45
    assert network['components_after']==1 and not network['uncovered']
    assert turns['source']=='meshes' and turns['passes']==network['sweep']==a['turns']
    assert turns['total']==turns['passes']['can_after']==61
    assert all(not v['blocked'] and not v['uncovered_over_3mm'] for v in data('gate_sweep').values())
    paint=data('paint_checks')
    assert len(paint['position'])==39 and paint['min_coverage']>.999 and not paint['old_conflicts'] and not paint['hidden']
    assert not data('footprints_test')['origins_on_pavement']
    col=data('collisions_'+tag)
    assert not col['overlaps'] and not col['origin_violations'] and col['plants']==a['plants']
    ground=data('ground_clearance')
    assert not ground['summary']['soil_piercings'] and ground['min_gap_m']>=-.0001
    preview=data('preview_render_test')
    assert preview['passed'] and preview['same_terrain'] and preview['same_road_data']
    assert preview['identical_surface_tables']==len(ground['detail'])==98
    assert set(preview['measurements'])=={'pondField','eye_S02','eye_C11side'}
    assert sha(O/'pond_north.png')==preview['measurements']['pondField']['gpu']['current']
    for case in preview['measurements'].values():
        assert case['gpu']['mean_absolute_channel']<.01 and case['gpu']['peak']<=5
        assert all(t['mean_absolute_channel']<.01 for t in case['cpu'].values())
    live=data('live_state')
    assert sha(S/'switch9.py')==live['preview']
    assert live['objects']==p['objects']==a['objects']==2661 and not live['dirty']
    assert live['source']==base and live['materials']==77 and live['images']==75
    profiles=data('viewer_master')['types']
    assert sum(q['full_count'] for q in profiles.values())==1592
    assert all(q['faces']<=q['prior_faces'] for q in profiles.values())
    for name in ('viewer_master','viewer_delivery','viewer_'+tag):
        view=data(name)
        assert view['initial_to_previous_and_back'] and view['types']==profiles,name
    checkpoints=read(B.parent/'checkpoints.json')['staging_snapshots']
    assert len(checkpoints)==8 and checkpoints[-1]['sha256']==preview['previous']
    cat=read(S/'catalog9.json')
    pairs=data('images_pairs')['shots'];shows=data('images_shows');refs=data('images_refs')
    assert len(pairs)==66 and len(shows)==len(refs)==8
    assert {(q['view'],q['kind'])for q in pairs}=={(e['key'],k) for e in cat['pairs'] for k in ('before','after')}
    for q in pairs:assert sha(O/q['kind']/(q['view']+'.jpg'))==q['saved'],q
    for q in shows:assert sha(O/'final'/(q['view']+'.png'))==q['saved']==q['source']
    for q,e in zip(refs,cat['refs'],strict=True):
        assert e['file']==q['pano'] and sha(R/'素材/references'/q['pano'])==q['source']
        assert sha(O/'refs'/(e['key']+'.jpg'))==q['saved']
    for e in cat['pairs']+cat['shows']+cat['refs']:assert (O/'thumbs'/(e['key']+'.jpg')).stat().st_size>0
    html=(S/'gallery9.template.html').read_text(encoding='utf-8')
    html=html.replace('##DATA##',json.dumps(cat,ensure_ascii=False)).replace('##FRAME##',json.dumps(data('plan_frame')))
    assert html==(O/'index.html').read_text(encoding='utf-8')
    qa=data('gallery_qa');assert not qa['errors'] and not qa['loads_failed']
    assert qa['pond_and_viewer'] and qa['pairs']==33 and qa['showcase']==qa['reference']==8
    for name in ('network.png','before_after.jpg','showcase.jpg','plan.png','turns.png','pond_north.png','viewport_comparison.jpg'):assert (O/name).stat().st_size>10000
    for script in S.glob('*.py'):ast.parse(script.read_text(encoding='utf-8-sig'),filename=script.name)
    links=0
    for doc in [W/'09_道路網規劃與完善.md',W/'errata_720yun.md',W/'refine_log.md',S/'README.md',O/'README.md']:
        body=doc.read_text(encoding='utf-8-sig')
        if doc.name=='refine_log.md':body='\n'.join(line for line in body.splitlines() if ' P09 ' in line)
        assert body.strip(),doc
        for href in re.findall(r'\]\(([^)]+)\)',body):
            target=unquote(href.partition('#')[0])
            if not target or target.startswith(('http://','https://')):continue
            assert (doc.parent/target).exists(), (doc.name,target)
            links+=1
    cert=O/'package_sha256.json'
    if cert.exists():
        manifest=read(cert)
        assert manifest['release']==s and manifest['algorithm']=='SHA256'
        hashes=manifest['sha256']
        assert hashes[(M/p['model']).relative_to(R).as_posix()]==s
        assert (S/'check_package9.py').relative_to(R).as_posix() in hashes
        for key,value in hashes.items():
            f=(R/key).resolve()
            assert f.is_relative_to(R) and sha(f)==value,key
    else:hashes={}
    print(json.dumps(dict(model=s,master_matches=master_matches,objects=d['objects'],backup_files=len(receipt),
        walks=a['walks'],road_lines=drive['total'],angles=turns['total'],ground_layers=len(ground['detail']),
        panoramas=len(ar),renders=len(pairs)+len(shows)+1,local_links=links,hashed_files=len(hashes)),indent=2))
if __name__=='__main__':check()
