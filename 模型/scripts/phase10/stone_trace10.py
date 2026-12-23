"""Measurements of four red characters on the visible face in #54.
Rescale the sampling window for perspective. Preserve the handwriting as outline meshes.
"""
from trace10 import *
def build():
    from PIL import Image
    photo=Image.open(T/'official/54.jpg').convert('RGB')
    w,h=912,304
    a=np.array(photo.crop(tuple(int(t/680*photo.width) for t in [80,185,471,397])),float)
    x,y=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
    p=np.array([[88,211],[466,244],[466,375],[88,384]])-[80,185]
    co=np.array([(1-x)*(1-y),x*(1-y),x*y,(1-x)*y]).transpose(1,2,0)@(p*photo.width/680)
    r,g,b=[map_coordinates(z,[co[:,:,1],co[:,:,0]],order=1) for z in a.transpose(2,0,1)]
    mask=(r-g>62)&(r-b>32)&(r>118)
    ids,n=label(mask);keep=np.bincount(ids.ravel())>=24;keep[0]=False
    mask=gaussian_filter(keep[ids].astype(float),1.15)>.42
    v,f,e=polygonize(mask)
    np.savez_compressed(S/'stone_relief.npz',stone=v,stone_f=f,stone_e=e)
    out=Image.new('RGB',(w,h),'#ccc2b7')
    draw=ImageDraw.Draw(out)
    for face in f:draw.polygon([tuple(u)for u in v[face]*[w,-h]+[w/2,h/2]],fill='#ce231c')
    out.save(T/'stone_mask.png')
    say(len(v),len(f))
if __name__=='__main__':build()