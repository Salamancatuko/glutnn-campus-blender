from scheme8 import *
def slope(p,t):
    a,b,c=p[t].astype('d').transpose(1,0,2);n=np.cross(b-a,c-a);area=n[:,2]/2;g=np.linalg.norm(n[:,:2],axis=1)/np.maximum(n[:,2],1.e-15)
    return area,g,((a+b+c)/3)[:,:2]
def compute():
    a=np.load(D/'grades.npz')
    for k in a.files[1:]:
        p=a[k];v,t,c=mesh(k);old,g0,w=slope(v,t);area,g,m=slope(p,t)
        I=(area>.001)&(g>.18)
        print(k,'>18',round(float(old[g0>.18].sum()),2),'->',round(float(area[g>.18].sum()),2),'max',round(float(g[area>.005].max()),2))
        if I.any():
            h=sh.union_all(sh.polygons(p[t[I],:2]))
            print([(round(o.area,2),tuple(round(z,1) for z in o.bounds)) for o in sorted(sh.get_parts(h),key=lambda o:-o.area)[:9] if o.area>.2])
if __name__=='__main__':compute()