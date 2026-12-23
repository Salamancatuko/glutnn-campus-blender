import numpy as np,bpy
from pathlib import Path
for p in (Path(__file__).resolve().parents[3]/'素材/assets/polyhaven').glob('*/4k.hdr'):
    img=bpy.data.images.load(str(p))
    w,h=img.size
    data=np.empty(w*h*4,dtype=np.float32)
    img.pixels.foreach_get(data)
    rgb=data.reshape(h,w,4)[:,:,:3]
    y,x=np.unravel_index(np.argmax(rgb.sum(axis=2)),(h,w))
    print(p.parent.name,(w,h),x/w,y/h,rgb[y,x],np.median(rgb[h//2::5,::5],axis=(0,1)),np.mean(rgb[h//2:],axis=(0,1),dtype='float64'),rgb[int(h*.55),::920])