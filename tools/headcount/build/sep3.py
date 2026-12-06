"""Rev 3 6 ft check, per space (Checklist s.13, Rod Dec 6 late).
Two heads closer than 6 ft are a violation only if they share a space:
  - same room in rooms.py / commons2.py (open plans are already one room there), or
  - different rooms but no full-height wall between them (no wall line found
    on the straight segment between the heads, read off the 144 dpi render).
Balcony dry sidewalls (M) are skipped.
"""
import math, itertools, numpy as np
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
_c={}
def _img(png):
    if png not in _c: _c[png]=np.asarray(Image.open(png).convert('L'))
    return _c[png]
def wall_between(png,a,b,run=4):
    """True if a dark run of >= `run` px (a wall line) crosses the segment a->b."""
    A=_img(png); n=int(math.hypot(b[0]-a[0],b[1]-a[1]))
    if n<2: return False
    best=cur=0
    for t in np.linspace(0.08,0.92,n):
        x=int(round(a[0]+(b[0]-a[0])*t)); y=int(round(a[1]+(b[1]-a[1])*t))
        if A[y,x]<90: cur+=1; best=max(best,cur)
        else: cur=0
    return best>=run
def pairs(pts,ppf,png,minsep=6.0):
    """pts: (x,y,type,room). Returns (violations, cleared_by_wall)."""
    a=[i for i,p in enumerate(pts) if p[2]!='M']; bad=[]; ok=[]
    for i,j in itertools.combinations(a,2):
        d=math.hypot(pts[i][0]-pts[j][0],pts[i][1]-pts[j][1])/ppf
        if d>=minsep: continue
        if pts[i][3]==pts[j][3]: bad.append((round(d,1),i,j,'same room'))
        elif wall_between(png,pts[i][:2],pts[j][:2]): ok.append((round(d,1),i,j,'wall'))
        else: bad.append((round(d,1),i,j,'no wall found'))
    return sorted(bad),sorted(ok)

# House rule (Rod, Dec 6): doors count as walls - assume every door is closed and part of the wall.
# Pairs below were checked by eye on the renders (Rev 3): the segment ran through a door, so the
# wall exception applies. A doorway or cased opening with no door is NOT a wall (e.g. 2C Den).
DOORWAY={('1A','Bath','WIC'),('1F','Laundry','Liv/Kit/Hall/Entry'),('2B','Closet 03','Hall/Entry/Kit/Liv'),
         ('2C','M.Bath','M.Bed'),('2C-ACC','M.Bath','M.Bed')}
def doorway(u,r1,r2): return (u,r1,r2) in DOORWAY or (u,r2,r1) in DOORWAY
