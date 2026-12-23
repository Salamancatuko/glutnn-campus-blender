"""Rectify the two seal forms from the south-facing stone in campus photo 06."""
from paths10 import *
from trace10 import polygonize
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter,label
def main():
    crop=np.array(Image.open(T/'official/06.jpg').convert('RGB').crop((1503,1831,2714,2197)),float)
    ref=np.array([[131,66],[1044,72],[1108,245],[86,235]])
    data={};test=[]
    for name,a,b in [('west',.176,.359),('east',.63,.818)]:
        x,y=np.meshgrid(np.linspace(a,b,210),np.linspace(.085,.92,210))
        co=np.array([(1-x)*(1-y),x*(1-y),x*y,(1-x)*y]).transpose(1,2,0)@ref
        r,g,z=[map_coordinates(c,[co[:,:,1],co[:,:,0]],order=1) for c in crop.transpose(2,0,1)]
        bg=gaussian_filter(r+g,19)
        mip=(r+g>bg+18)&(r>207)&(r-z>10)
        mip[:21,:21]=False
        L,n=label(mip);keep=np.bincount(L.ravel())>86;keep[0]=False
        mask=gaussian_filter(keep[L].astype(float),1.06)>.38
        v,f,e=polygonize(mask);data[name]=v;data[name+'_f']=f;data[name+'_e']=e
        test.append(mask)
    Image.fromarray(np.hstack(test)).save(T/'seal-test.png')
    np.savez_compressed(S/'seal_relief.npz',**data)
if __name__=='__main__':main()