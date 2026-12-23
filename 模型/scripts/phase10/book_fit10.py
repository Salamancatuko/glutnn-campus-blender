"""Fit the visible path centreline from the campus's own georeferenced orthophoto.
The 7x inspection window is recorded explicitly. The eastern rim is partly obscured by foliage.
"""
from paths10 import *
def main():
    pts=np.array([[184,246],[200,208],[224,193],[260,172],[280,173],[342,295],[316,330],[274,330],[239,317],[196,291]])
    m=js(reference/'sat_meta.json');u=m['m_per_px_x'];v=m['m_per_px_y']
    pix=pts/7+np.array([round((350-m['x_min'])/u),round(m['y_max']/v)])
    q=pix*[u,-v]+[m['x_min'],m['y_max']]
    f=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],(q*q).sum(axis=1),rcond=None)[0]
    c=f[:2];rr=np.sqrt(f[2]+c@c);residual=np.linalg.norm(q-c,axis=1)-rr
    out=dict(source='素材/references/campus_sat_ortho.png',source_sha256=sha(reference/'campus_sat_ortho.png'),sample_px=pix,
        visible_arc_m=q,fit_xy_m=c,radius_m=rr,rms_m=float(np.sqrt(np.mean(residual**2))),adopted_xy_m=c.round(2),adopted_radius_m=round(rr,2),
        note='Indicative circle only. Canopy hides portions of the path. Margins, carved stone, lamps and the two connections are inferred locally.')
    say(out['adopted_xy_m'],out['adopted_radius_m'],out['rms_m'])
    save(O/'book_fit.json',out)
if __name__=='__main__':main()