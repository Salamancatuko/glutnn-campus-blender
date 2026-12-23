"""Map the signed difference in the sampled ground, with measured site geometry in metres."""
from site_data import *
from release import sha,src,master
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
from shapely.plotting import plot_polygon
def font(s,b=False):
    return FontProperties(fname='C:/Windows/Fonts/'+('msjhbd' if b else 'msjh')+'.ttc',size=s)
ink='#183733';green='#006650';mid='#4b6661';paper='#f8f8f3'
def main():
    pub=read(D/'published.json')
    assert pub['sha256']==sha(src)==sha(master)
    grid=np.load(D/'grade_phase07_5m.npz')
    val=grid['delta_m'];g=read(D/'grade_report.json')
    assert np.array_equal(grid['z_original_m'],z0) and np.array_equal(val,grid['z_ground_m']-z0)
    assert np.array_equal(grid['x_m'],x0) and np.array_equal(grid['y_m'],y0)
    fp=read(D/'footprints_phase07.json')
    elev=fp['phase07']['base_delta_m']
    name=['食堂','俊逸園','逸群園','博雅樓','體育館','西看台','弧形看台']
    ids=['C01','C05','C07','C15','D01','D02','D03']
    terrain=np.load(D/'terrain_delivery.npz')
    fig=plt.figure(figsize=(16,9),facecolor=paper)
    def text(x,y,v,s=12,col=ink,b=False,align='left'):
        fig.text(x,y,v,fontproperties=font(s,b),ha=align,va='center',color=col)
    text(.034,.937,'校區地形高差',27,ink,True)
    text(.205,.93,'階段 7 減去 6.6.1 的地面標高，單位為公尺。',14,mid)
    text(.963,.936,'PHASE    07',16,green,True,'right')
    ax=fig.add_axes((.035,.226,.675,.637))
    ax.set_aspect('equal')
    ax.set_axis_off()
    cmap=LinearSegmentedColormap.from_list('grade',['#124480','#4193c1','#95c5d4','#eeefe8','#f4bf80','#d96539','#912e27'],N=513)
    sample=ax.imshow(val,origin='lower',extent=(x0[0]-2.5,x0[-1]+2.5,y0[0]-2.5,y0[-1]+2.5),interpolation='nearest',cmap=cmap,norm=Normalize(-8.5,8.5))
    for k in terrain.files:
        if not k.startswith('Env_Road_') or '__' in k or 'Curbs' in k:continue
        ax.add_collection(PolyCollection(terrain[k][terrain[k+'__tri'],:2],facecolor='#7c8b86',edgecolor='none',antialiased=False))
    for k,poly in outline.items():
        plot_polygon(poly,ax=ax,add_points=False,facecolor=ink if k in elev else '#fdfbf6',edgecolor=ink,linewidth=.6,alpha=.94)
    for lake in lakes:plot_polygon(lake,ax=ax,add_points=False,facecolor='#62bbc4',edgecolor='#0e575e',linewidth=.8)
    plot_polygon(oval,ax=ax,add_points=False,facecolor='none',edgecolor=mid,linewidth=.75)
    for k,poly in outline.items():
        if k in ids:
            x,y={'D02':(-161.,-86.),'D03':(-111.,7.)}.get(k,poly.centroid.coords[0])
            ax.text(x,y,k,color='white',ha='center',va='center',fontproperties=font(9,True),bbox=dict(boxstyle='round,pad=.2',fc=ink,ec='none'))
    for x,y,t in [(154,-24,'圖書館'),(330,-150,'飛夢湖'),(254,-260,'南門'),(-93,-117,'操場'),(180,93,'北塘'),(520,-62,'實訓樓')]:
        ax.text(x,y,t,ha='center',va='center',color=ink,fontproperties=font(9,True),bbox=dict(boxstyle='round,pad=.22',fc=paper,ec='none',alpha=.94))
    ax.set_xlim(-456,683);ax.set_ylim(-328,326)
    ax.plot([504,504,604,604],[242,237,237,242],color=ink,lw=1.8)
    ax.text(554,251,'100 m',color=ink,ha='center',fontproperties=font(10,True))
    ax.arrow(642,231,0,36,head_width=13,head_length=19,color=ink)
    ax.text(642,291,'N',color=ink,ha='center',fontproperties=font(10,True))
    cb=fig.colorbar(sample,cax=fig.add_axes((.125,.179,.49,.022)),orientation='horizontal',ticks=range(-8,9,2))
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=10,length=3,colors=ink)
    text(.05,.192,'降低地面',11,'#164b86',True);text(.635,.192,'抬高地面',11,'#963325',True)
    text(.746,.838,'七處基底標高',17,ink,True)
    for x,t in [(.747,'建築'),(.884,'原'),(.924,'新'),(.97,'差值')]:
        text(x,.776,t,11,mid,True,'left' if x<.8 else 'right')
    for i,k in enumerate(ids):
        y=.724-i*.047
        text(.747,y,k+'  '+name[i],10.5,ink,True)
        z=buildings[k]['base_z']
        for x,n in [(.884,z),(.924,z+elev[k]),(.97,elev[k])]:
            text(x,y,f'{n:.2f}',11,ink if n>=0 else '#14578b',False,'right')
    text(.747,.345,'車道中心線最大縱坡',12,mid,True)
    text(.747,.284,f"{g['roads_old']['max_grade']:.2%}   →   {g['roads_new']['max_grade']:.2%}",17,green,True)
    text(.747,.218,'縱坡超過 15% 的路段',12,mid,True)
    text(.747,.166,f"{g['roads_old']['over_15_m']:.0f} m   →   {g['roads_new']['over_15']:.0f} m",17,green,True)
    text(.035,.076,'以南門為高程基準，色階按兩版地形每 5 m 取樣繪製。建物與水面符號覆蓋局部地形。原始 DEM 網格間距為 30 m。',11,mid)
    text(.035,.04,'地形依實景及建物銜接推估。道路前後有局部調線，縱坡統計不含步道、台階及周邊山坡。',11,mid)
    text(.966,.041,pub['sha256'][:12],10,mid,False,'right')
    fig.savefig(D/'grade_delta.png',dpi=155);plt.close(fig)
if __name__=='__main__':main()
