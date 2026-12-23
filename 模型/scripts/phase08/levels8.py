from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from traverse8 import tops,floor
from math import sin,cos,radians
def runs():
    extra=read(D/'plan.json')['flights']
    data={i['name']:i for i in read(Q/'flight_data.json') if i['name'] not in ('Dorm9','Boya','Training_E')}
    for k,f in extra.items():data[k]=dict(**f,axis=('W' if k.endswith('_W') else 'N'))
    if B.objects.get('P08_Stair_WestBranch'):data['WestBranch']=dict(**read(D/'westbranch.json'),axis='N')
    if B.objects.get('P08_Stair_D04_East'):
        for k,f in read(D/'annex.json')['flights'].items():data[k]=dict(**f,axis='N')
    data['C01']=dict(**read(D/'canteen.json')['flight'],axis='N')
    for j,(v,w,s,t,n) in enumerate(read(D/'admin_runs.json')):
        data['admin_'+str(j)]=dict(axis='N',width=7.22,x=149.50,y0=v,y1=w,z0=s,z1=t)
    data['C09']=dict(axis='N',width=10.60,x=67.,y0=41.39,y1=47.50,z0=15.65,z1=18.88)
    return data
def elevation(g,d,u,v,cap=100.):
    x=d['x']+u
    if d['axis']=='W':X,Y=-v,x
    elif d['axis']=='E':X,Y=v,-x
    else:X,Y=x,v
    return floor(g,X,Y,cap)
def run():
    g=tops();data=runs()
    rows={}
    for k,d in data.items():
        p=[]
        for i in [0.,-.31,.31,-.43,.43]:
            u=d['width']*(i if i else .146)
            a,b,c,e=[elevation(g,d,u,v,max(d['z0'],d['z1'])+.87) for v in [d['y0']-.035,d['y0']+.055,d['y1']-.055,d['y1']+.035]]
            p.append([a,b,c,e])
        items=[(a[0],b[0]-a[0],c[0],e[0]-c[0]) for a,b,c,e in p]
        m=np.array(items).round(3)
        log(k,*m[:,1].min(0,keepdims=True),m[:,1].max(),'top',m[:,3].min(),m[:,3].max(),'from',p[0][0][1],'to',p[0][3][1])
        rows[k]=dict(details=p,report=m)
    save(D/('steps_'+args()[0]+'.json'),dict(sha=sha(B.filepath),samples=rows))
if __name__=='__main__':run()