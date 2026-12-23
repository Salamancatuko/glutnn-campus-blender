"""Convert photographed red calligraphy on the boulder at the library into low-relief outlines."""
from trace10 import *
def build():
    data={}
    for k,idx,co,w,h in [('read','23',(.165,.757,.623,.9999),908,333)]:
        im=Image.open(T/f'official/{idx}.jpg').convert('RGB')
        crop=im.crop([round(u*t) for u,t in zip(co,im.size*2)])
        r,g,b=np.array(crop.resize((w,h),Image.Resampling.BICUBIC),float).transpose(2,0,1)
        mask=(r-g>49)&(r-b>32)&(r>66)
        ids,n=label(mask);keep=np.bincount(ids.ravel())>=85;keep[0]=False
        mask=gaussian_filter(keep[ids].astype(float),.942)>.438
        v,f,e=polygonize(mask);data[k]=v;data[k+'_f']=f;data[k+'_e']=e
        out=Image.new('RGB',(w,h),'#dad1c2')
        draw=ImageDraw.Draw(out)
        for face in f:draw.polygon([tuple(z) for z in v[face]*[w,-h]+[w/2,h/2]],fill='#be2c22')
        out.save(T/(k+'_mask.png'))
        say(k,len(v),len(f))
    np.savez_compressed(S/'campus_relief.npz',**data)
if __name__=='__main__':build()