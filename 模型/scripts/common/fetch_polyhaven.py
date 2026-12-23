from pathlib import Path
import requests,sys,json,time,hashlib,concurrent.futures as cf,re
from datetime import datetime
root=Path(__file__).resolve().parents[3]
base=root/'素材/assets/polyhaven'
base.mkdir(parents=True,exist_ok=True)
def log(t):
    print(t,flush=True)
    with (root/'開發文檔/refine_log.md').open('a',encoding='utf-8') as f:f.write(f'- {datetime.now().isoformat(timespec="seconds")} P06 {t}\n')
def get(url):
    for i in range(3):
        try:
            r=requests.get(url,headers={'User-Agent':'CampusArchViz/1.0 (local Blender study)'},timeout=(12,50))
            r.raise_for_status()
            return r
        except Exception:
            if i==2:raise
            time.sleep(i+1)
def api(key):
    p=base/(key.replace('/','_').replace('?t=','_')+'.json')
    if not p.exists():p.write_text(json.dumps(get('https://api.polyhaven.com/'+key).json(),ensure_ascii=False,indent=1),encoding='utf-8')
    return json.loads(p.read_text(encoding='utf-8'))
if __name__=='__main__' and 'index' in sys.argv:
    for key in ('models','textures','hdris'):
        db=api('assets?t='+key)
        print(len(db))
        if key=='models': print(' '.join(k for k in db if re.search(r'tree|oak|pine|bush|grass|plant|palm|fern|shrub|leaf|rock|reed|flower|birch|maple|willow|aloe|hedge|ivy',k,re.I)))
        if key=='textures':print(' '.join(k for k in db if re.search(r'asphalt|aerial_grass|roof|plaster|forest_floor|concrete_wall|pavement|paving|leaves|leaf|grass|bark|rock_wall',k,re.I)))
        if key=='hdris':print(' '.join(k for k,v in db.items() if 'outdoor' in v['categories'] and ('evening' in v['categories'] or 'partly cloudy' in v['categories'] or 'sunset' in v['categories']))[:1150])
textures='worn_asphalt concrete_wall_004 rock_wall_02 clay_roof_tiles_02 grey_roof_tiles white_plaster_02 grey_plaster_02 grass_ground forest_floor rectangular_paving leafy_grass bark_willow'.split()
skies='kloofendal_38d_partly_cloudy_puresky qwantani_dusk_2_puresky'.split()
models='shrub_01 grass_medium_01 island_tree_01 tree_small_02 jacaranda_tree shrub_03 rock_moss_set_01'.split()
def fetch(n):
    f=api('files/'+n)
    target=base/n
    target.mkdir(exist_ok=True)
    def save(rel,data):
        p=target/rel
        assert p.resolve().is_relative_to(target.resolve())
        p.parent.mkdir(exist_ok=True,parents=True)
        def valid(raw):return len(raw)==data['size'] and hashlib.md5(raw).hexdigest()==data['md5']
        if p.exists() and valid(p.read_bytes()):return
        raw=get(data['url']).content
        assert valid(raw),(n,rel,len(raw),data['size'])
        p.write_bytes(raw)
    if n in skies:save('4k.hdr',f['hdri']['4k']['hdr'])
    elif n in models:
        info=f['blend']['1k']['blend']
        save(n+'.blend',info)
        for k,v in info['include'].items():save(k,v)
    else:
        for k in ['Diffuse','Rough','nor_gl']:save(k+'.jpg',f[k]['2k']['jpg'])
    (target/'verified.txt').write_text(f'Poly Haven CC0 https://polyhaven.com/a/{n}\n',encoding='utf-8')
    return n
if __name__=='__main__' and 'download' in sys.argv:
    with cf.ThreadPoolExecutor(4) as pool:
        jobs={pool.submit(fetch,n):n for n in (sys.argv[2:] or textures+skies+models)}
        for job in cf.as_completed(jobs):
            if job.exception():log('下載異常 '+jobs[job]+' '+str(job.exception()))
            else:log('已驗證素材 assets/polyhaven/'+job.result()+'，待場景測試。')
