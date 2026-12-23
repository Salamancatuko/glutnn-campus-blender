"""Recover column outlines directly from the s_3623712 cubemap.
Use measured pigments, not guesses at the individual characters.
"""
from paths10 import *
from trace10 import polygonize
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates,gaussian_filter,label
def survey():
    q=reference/'s_3623712'
    # Widen the analysis plane across the cube seam, aimed 38 degrees left of b.
    # Angle of the plate is defined by right-handed rotations on the two 90-degree faces.
    x,z=np.meshgrid((np.arange(1580)-790)/1450.,(np.arange(600)+30)/1450.)
    t=np.deg2rad(38)
    w=x*np.cos(t)-np.sin(t);v=np.cos(t)+x*np.sin(t)
    rgb=np.zeros((600,1580,3))
    for k,dx,dy,visible in [('b',w/v,z/v,v>=-w),('r',v/-w,z/-w,v<-w)]:
        im=Image.open(q/('pano_'+k+'.jpg')).convert('RGB')
        n=im.width;v0=np.array(im)
        for j in range(3):
            rgb[:,:,j][visible]=map_coordinates(v0[:,:,j],[(dy[visible]+1)*n/2-.5,(dx[visible]+1)*n/2-.5],order=1,mode='nearest')
    return rgb
def main():
    a=survey()
    Image.fromarray(a.astype('uint8')).save(T/'bookSurvey.jpg',quality=97)
    windows=[(205,479,195,-57,32,62),(185,410,296,135,22,51),(176,419,392,260,26,45),
             (140,347,470,417,27,56),(158,394,679,731,27,50),(148,365,751,852,20,44),
             (201,461,882,1044,23,52),(174,399,950,1123,26,52)]
    data={};panels=[]
    for i,(ya,yb,ua,ub,wa,wb) in enumerate(windows):
        w,h=156,1280
        x,y=np.meshgrid(np.linspace(-1,1,w),np.linspace(0,1,h))
        t=y/(1.49-.49*y)
        u=(ua+x*wa)*(1.-t)+(ub+x*wb)*t+160
        v=ya*(1.-t)+yb*t
        r,g,b=[map_coordinates(c,[v,u],order=1) for c in a.transpose(2,0,1)]
        q=r-g-.15*np.maximum(b-g,0)
        delta=gaussian_filter(g,14)-g
        pigment=gaussian_filter(q,10)
        p=(delta+.33*q>14.4)&(pigment>1)&((q>-8)|(delta>29))
        p|=(q>32)&(g<119)&(pigment>8)
        p[:8]=False;p[-6:]=False
        l0,n=label(p);keep=np.bincount(l0.ravel())>52;keep[0]=False
        mask=gaussian_filter(keep[l0].astype(float),1.64)>.372
        polys,faces,edges=polygonize(mask)
        k='line'+str(i);data[k]=polys;data[k+'_f']=faces;data[k+'_e']=edges
        panels.append(mask)
    Image.fromarray(np.hstack(panels)).save(T/'bookMask.png')
    np.savez_compressed(S/'book_relief.npz',**data)
if __name__=='__main__':main()