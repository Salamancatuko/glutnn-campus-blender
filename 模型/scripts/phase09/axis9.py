"""Use the original plan vertices, including short terminal curves.
The separate vertical profile resampling spans some of these bends."""
from network9 import *
def export():
    paths={str(k):dict(xy=list(l.coords),width=w,length=l.length,kind=t) for k,(l,w,t)in streets.items()}
    assert paths.keys()==read(Q/'profiles.json').keys() and len(paths)==45
    save(OUT/'centerlines.json',paths)
if __name__=='__main__':export()