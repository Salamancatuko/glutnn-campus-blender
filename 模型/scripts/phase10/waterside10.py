"""Waterside silhouettes. Original P06 linked broadleaf trees. Twin lanterns are based on #48.
Mount the poles on dry land next to the two established paths. Do not touch either water surface.
"""
from kit10 import *
G='Lakeside planting and lanterns'
def light(g,x,y,z,ang):
    p=V((x,y,z))-g.p;m=Rz(ang)
    def at(a,b,c):return p+m@V((a,b,c))
    def rect(a,b,c,u,v,w,s,r=I):g.box(at(a,b,c),(u,v,w),s,m@r)
    black='MAT_Mullion_Charcoal'
    rect(0,0,-.123,.362,.36,.286,stone)
    rect(0,0,.086,.26,.26,.136,dark)
    rect(0,0,.519,.15,.15,.82,black)
    rect(0,0,.902,.226,.22,.045,metal)
    rect(0,0,.944,.202,.206,.053,dark)
    rect(0,0,2.286,.101,.108,2.83,black)
    rect(0,0,3.68,.145,.141,.094,dark)
    for side,h in [(-1,3.071),(1,3.598)]:
        x=side*.444
        rect(x*.57,0,h,.592,.081,.069,black)
        rect(.037*side,0,h-.093,.133,.121,.253,black)
        g.beam(at(.022*side,0,h-.265),at(.277*side,0,h),.036,.036,dark)
        g.tube(at(x,0,h-.172),at(x,0,h),.029,black,9)
        for a,c,r,d in [(-.167,.056,.39,.39),(-.218,.053,.318,.316),(-.485,.494,.286,.286),(-.749,.065,.338,.338),(-.814,.088,.176,.176)]:
            rect(x,0,h+a,r,d,c,'MAT_Lamp_Glow' if r==.286 else black)
        for i in [-1,1]:
            for j in [-1,1]:rect(x+.141*i,.141*j,h-.482,.026,.026,.556,black)
            rect(x,.144*i,h-.319,.284,.03,.024,black)
            rect(x+.144*i,0,h-.319,.032,.283,.024,black)
def maples():
    src=B.objects['Tree_Lk_0607'];output=[]
    specs=[(319.6,-124.4,.912,1.561),(324.1,-121.5,.796,3.762),(329.6,-119.3,1.061,4.712),
      (342,-112,.863,.464),(346.65,-106.96,1.148,2.442),(352.27,-109.24,.924,5.472),(356.58,-106.97,.811,2.13)]
    for i,(x,y,s,rot)in enumerate(specs):
        z=height(x,y)
        assert height(x,y,'Env_Feimeng_Walkway')<-500 and -.72<z<1.6
        o=src.copy();o.name='P10_Bank_Tree_%02d'%i;group(G).objects.link(o)
        o.location=(x,y,z-.119*s);o.scale=(s*.878,s*.878,s*1.179);o.rotation_euler.z=rot
        output.append(dict(name=o.name,source=src.name,origin=list(o.location)))
    return output
def make():
    layout=js(S/'shores10.json');result={}
    for k,spec in layout.items():
        b=Batch(k.title()+'_Lanterns',G,(328,-151,0) if k=='lake' else (178,57,10))
        poles=[]
        for q in spec['lamps']:
            x,y=q['xy'];z=height(x,y)
            assert height(x,y,spec['deck'])<-500
            assert (k=='lake' and -.75<z<1.3) or (k=='pond' and 10<z<12.5)
            light(b,x,y,z,q['direction']);poles.append([x,y,z])
        b.finish(.004)
        result[k]=dict(count=len(poles),points=poles,min_path_offset=spec['verge'])
    return dict(source=['07','12','31','48','s_3623734','s_3623736'],lighting=result,trees=maples())