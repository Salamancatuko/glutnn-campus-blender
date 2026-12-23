"""Vertical gym sign from official aerial #25, rendered as small metal relief."""
from trace10 import *
def build():
    crop=Image.open(T/'official/25.jpg').convert('RGB').crop((1796,938,1843,1072))
    w=235;h=670
    r,g,b=np.array(crop.resize((w,h),Image.Resampling.BICUBIC),float).transpose(2,0,1)
    mask=(r<184)&(g<151)
    ids,n=label(mask);keep=np.bincount(ids.ravel())>=45;keep[0]=False
    mask=gaussian_filter(keep[ids].astype(float),.98)>.41
    v,f,e=polygonize(mask)
    np.savez_compressed(S/'gym_relief.npz',gym=v,gym_f=f,gym_e=e)
    out=Image.new('RGB',(w,h),'#edd7ac')
    draw=ImageDraw.Draw(out)
    for face in f:draw.polygon([tuple(z) for z in v[face]*[w,-h]+[w/2,h/2]],fill='#443634')
    out.save(T/'gym_mask.png')
    say(len(v),len(f))
if __name__=='__main__':build()