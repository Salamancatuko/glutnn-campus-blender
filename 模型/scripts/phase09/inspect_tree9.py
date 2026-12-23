"""Export tiny foot rings for each retained street tree from actual Blender assets."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *
for k in ('Tree_St_0001','Tree_St_0004'):
 o=get(k);p=coords(o);z=p[:,2];r=np.linalg.norm(p[:,:2],axis=1);t=triangles(o);f=p[t]
 a,b,c=f.transpose(1,0,2);n=np.cross(b-a,c-a)
 log(k,'bounds',p.min(0),p.max(0),'scale',o.scale)
 for h in (.01,.02,.03,.04,.05,.06,.07,.08,.09,.10,.125,.15,.175,.2,.25,.3,.35,.4,.5,.65):
  m=(abs(z-h)<(.005 if h<=.1 else .0125 if h<=.2 else .025))
  if m.any():log(h,int(m.sum()),np.percentile(r[m],[0,45,95,100]).round(3))
 i=np.where(f[:,:,2].max(1)<.7)[0];ii=i[np.argsort(-np.abs(n[i,2]))[:6]]
 for j in ii: log('base',round(n[j,2],3),np.round(np.max(r[t[j]]),4),f[j,:,2].round(4))
