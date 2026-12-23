"""Two poses of the original concertina barrier. No motion keys or animation.
Source mesh, material assignments and the 720yun closed view are retained."""
from kit8 import *
def gate_state():
    o=get('SG_Gate_West');m=o.data;closed=coords(o).astype(float);opened=closed.copy()
    assert not m.shape_keys
    links=[set()for _ in m.vertices]
    for e in m.edges:
        a,b=e.vertices;links[a].add(b);links[b].add(a)
    remaining=set(range(len(links)))
    anchor=-12.50;bay=6.8/16.;project=.148
    n=Counter()
    while remaining:
        ids=[remaining.pop()]
        for v in ids:
            nxt=remaining.intersection(links[v])
            remaining.difference_update(nxt);ids.extend(nxt)
        assert len(ids)==8
        p=closed[ids];c=p.mean(0);u=p-c
        dx,dy,h=np.ptp(p,axis=0)
        if dx>6.6:
            # The original pair of telescopic top and bottom tracks.
            opened[ids,0]=anchor+(p[:,0]-anchor)*project/bay
            n['tracks']+=1
        elif dx<.061 and h>1.55:
            opened[ids,0]=anchor+(c[0]-anchor)*project/bay+u[:,0]
            n['posts']+=1
        elif dx<.51 and 1.12<h<1.34:
            # Rotate each diagonal about its centre to conserve its length.
            dh=1.62*.72
            sign=np.sign(np.dot(u[:,0],u[:,2]))
            a=sign*(math.acos(project/math.hypot(dh,bay))-math.atan2(dh,bay))
            opened[ids,0]=anchor+(c[0]-anchor)*project/bay+u[:,0]*math.cos(a)-u[:,2]*math.sin(a)
            opened[ids,2]=c[2]+u[:,0]*math.sin(a)+u[:,2]*math.cos(a)
            assert np.max(abs(np.linalg.norm(opened[ids]-opened[ids].mean(0),axis=1)-np.linalg.norm(u,axis=1)))<1e-6
            n['braces']+=1
        else:n['fixed']+=1
    log('west gate',n,closed.min(0),opened.max(0))
    assert n==Counter(tracks=2,posts=34,braces=64,fixed=9)
    basis=o.shape_key_add(name='Basis',from_mix=False)
    key=o.shape_key_add(name='P09_Open',from_mix=False)
    key.data.foreach_set('co',np.ascontiguousarray(opened,dtype='f').ravel())
    key.value=1.
    o['P09_gate_guide']='P09_Open = 0 for the s_3623718 pose, 1 for campus exit.'
    assert np.array_equal(coords(o),closed)
    C.view_layer.update()
    return dict(counts=dict(n),slide=6.8-16*project,folded_pitch=project,source_pitch=bay,
        folded_x_max=opened[:,0].max(),source_x_max=closed[:,0].max(),key=key.name,value=key.value)