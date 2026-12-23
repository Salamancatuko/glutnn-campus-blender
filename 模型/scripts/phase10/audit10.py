"""Read-only parity check on a reopened file. Compare geometry, materials, lights and actual packed texture files."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import *
from kit10 import B,C,scene,V
from stage import sign
from invariants import matrix,digest,graph
from common.assemble_campus import audit_scene_cleanliness
from facades10 import SPEC
import bpy
def packed(t):return hashlib.sha256(t).hexdigest()
def record(x):return packed(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def nodes(tree):
    if not tree:return None
    return record([graph(tree),sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)for l in tree.links)])
def collect():
    index=sign()
    objs={};cameras={};miss=[]
    for k in B.objects:
        if k.type=='CAMERA':cameras[k.name]=[matrix(k),k.data.lens,k.data.sensor_width,k.data.shift_x,k.data.shift_y,k.data.clip_end]
        orig=[k.type,sorted(c.name for c in k.users_collection),k.parent.name if k.parent else '',k.hide_render,k.hide_viewport,[(mod.name,mod.type,mod.show_render,mod.show_viewport)for mod in k.modifiers]]
        if k.type=='MESH':orig.append([m.name if m else ''for m in k.data.materials])
        objs[k.name]=[matrix(k),record(orig),digest(k.data)[0] if k.type=='MESH' else '']
    imgs={}
    for im in B.images:
        if im.packed_file:
            imgs[im.name]=[int(im.size[0]),int(im.size[1]),im.colorspace_settings.name,packed(im.packed_file.data)]
        elif im.source=='FILE' and not Path(bpy.path.abspath(im.filepath)).is_file():miss.append(im.name)
    docs=js(START/'footprints_phase07.json')['buildings']
    roots={q['id']:matrix(B.objects[q['id']+('_Root'if q['id']=='B01_SouthGate' else '')])for q in docs}
    return dict(packed=imgs,missing=miss,materials={m.name:nodes(m.node_tree)for m in B.materials},
        graphs={m.name:nodes(m)for m in B.node_groups},cameras=cameras,
        roots=roots,lights={o.name:[matrix(o),o.data.type,o.data.energy,list(o.data.color)]for o in B.objects if o.type=='LIGHT'},
        environment={w.name:nodes(w.node_tree) for w in B.worlds},current=scene.world.name,
        objects=objs,index={k:v for k,v in index.items()if k!='materials'})
def main(tag):
    protected()
    v=collect()
    src=T/'baseline10.json'
    if tag=='base':
        require(B.filepath);save(src,v);say('registered',len(v['objects']),len(v['materials']),len(v['packed']),len(v['roots']));return
    old=js(src)
    new_lights=sorted(set(v['lights'])-set(old['lights']))
    assert new_lights==['P10_Cube_Spot_'+str(i) for i in range(1,5)]
    for key in new_lights:
        o=B.objects[key]
        assert o.data.name=='P10_Huizhi_Flood' and o.data.type=='SPOT'
        assert [g.name for g in o.users_collection]==['Lighting_Dusk']
    assert sorted(v['index']['lights'])==sorted(old['index']['lights']+['P10_Huizhi_Flood'])
    visual_hash=record(v)
    v['lights']={k:a for k,a in v['lights'].items()if k not in new_lights}
    v['index']['lights'].remove('P10_Huizhi_Flood')
    identical={k:v[k]==a for k,a in old.items()if k not in ['objects','materials']}
    mat=[k for k,val in old['materials'].items()if v['materials'].get(k)!=val]
    extra=sorted(set(v['materials'])-set(old['materials']))
    dup=[k for k in v['materials']if re.search(r'\.\d{3}$',k)]
    before=old['objects'];now=v['objects'];created=sorted(set(now)-set(before))
    assert not set(before)-set(now)
    move,field,change=[[k for k in before if now[k][j]!=before[k][j]]for j in range(3)]
    say('counts',len(now),len(created),'untouched collections',field[:7]);say('position',move[:20]);say('geometry',change)
    say('unchanged',identical,'materials different',mat[:4],'new',extra,'missing',v['missing'][:6])
    retained={};scatter={}
    for k in change:
        o=B.objects[k];m=o.get('P10_saved_mesh')
        if m:retained[k]=digest(B.meshes[m])[0]==before[k][2]
        if k in ('GN_Grass','GN_Shrub','P07_Live_Grass','P07_Live_Shrub','P07_Live_Copse','P07_Live_Canopy'):scatter[k]=len(o.data.vertices)
    clean=audit_scene_cleanliness()
    assert all(k.startswith('P10_') for k in created)
    num={};bad=[];mods=[];nm=[]
    for k in created:
        o=B.objects[k];m=o.data
        if k in new_lights:continue
        pts=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',pts)
        num[k]=[len(m.vertices),len(m.polygons)]
        if not np.isfinite(pts).all() or not (len(m.vertices) and len(m.polygons) and m.materials[:]):bad.append(k)
        if o.hide_render:bad.append(k)
        if not all(s.name in v['materials'] for s in m.materials):bad.append(k)
        if o.modifiers:mods.append(k)
        if re.search(r'\.\d{3}$',k):nm.append(k)
    appended=sum(len(B.meshes[B.objects[k]['P10_saved_mesh']].vertices)for k in retained)
    say('clean',clean['clean'],'bad',bad[:8],'restorable',len(retained),all(retained.values()),'warn names',nm[:5])
    valid=all(identical.values()) and all(retained.values()) and not (field or mat or dup or bad or v['missing'] or nm) and clean['clean']
    from avenue10 import LAMPS
    expected=set(LAMPS)|{'Env_Huizhi_Garden','Env_Huizhi_Inlays','Env_Feimeng_Pavilion','P06_Trim_B03_Training_West','B03_Training_West','P065_B03_Training_West','C09_Xiuya_South','P065_C09_Xiuya_South'}|{k for k,_,_ in SPEC}
    assert set(retained)==expected and set(change)==set(retained)|set(scatter)
    assert set(move)<={'Tree_St_0011','Tree_St_0075','Tree_St_0123','Tree_St_0002','Tree_St_0004','Palm_Ax_027','Palm_Ax_029','Palm_Pk_077'}
    assert len(old['materials'])==77 and extra==['P10_Botanical','P10_Enamel']
    assert scene['campus_revision']==dest.stem and scene['P10_source']==ORI
    amt=len(v['packed']);assert amt==75
    hdr=[n.image.name for n in scene.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT' and n.image]
    assert set(hdr).issubset(v['packed'])
    assert len(hdr)==2,hdr
    names={k:B.objects[k]['P10_display_name']for k,t,_ in SPEC}
    assert names=={k:t for k,t,_ in SPEC}
    data=dict(sha256=sha(B.filepath),readback=Path(B.filepath).name,source=ORI,created=stamp(),passed=valid,objects=len(now),
        previous_count=len(before),created_count=len(created),new_vertices=sum(n[0]for n in num.values()),new_polygons=sum(n[1]for n in num.values()),
        new_meshes=num,original_vertices_retained=appended,retained=retained,trees_moved=move,point_layers=scatter,changed_geometry=change,
        unchanged_geometry_count=sum(1 for k,v0 in before.items() if v0[2] and k not in change),
        unchanged_roots=len(v['roots']),unchanged_cameras=len(v['cameras']),unchanged_lights=len(v['lights']),
        same=identical,preserved_materials=len(old['materials']),all_materials=len(v['materials']),new_materials=extra,duplicates=dup,
        packed=amt,hdr=hdr,missing=v['missing'],clean=clean['clean'],parity_fingerprint=visual_hash,added_dusk_lights=new_lights,labels=names)
    save(T/('audit_'+tag+'.json'),data)
    assert valid
    say('OK',len(created),'new objects',len(retained),'recoverable changes',data['parity_fingerprint'][:15])
if __name__=='__main__':main(args()[0])