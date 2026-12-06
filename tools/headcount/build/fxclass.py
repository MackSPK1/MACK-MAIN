"""Rev 3 fixture classifier (Checklist s.13, Rod Dec 6 late).
Reads each RCP ceiling symbol and tags it by what it is, per the A-110 ceiling legend
and the E-001 luminaire schedule / E-30x unit plans:
  PEND  decorative pendant: ring with a center dot (36 px living/bed 'pendant' per RCP
        legend; 15 px ring with a dot = island pendant, type C on E-30x)  -> OBSTRUCTION
  DL    surface downlight: bold ring, open center (15 px = A1 7in., 27/22 legend) -> not
  FAN   ceiling fan (none found on Commerce IV)                       -> OBSTRUCTION
  D     diffuser / grille (X-box)                                       -> OBSTRUCTION
  BG    grey background linework (cabinets, plumbing xref)              -> ignored
Center dot is read off the 144 dpi render (same vector disc is used for both 15 px kinds).
"""
import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import pdfplumber, numpy as np
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
_png={}
def _img(png):
    if png not in _png: _png[png]=np.asarray(Image.open(png).convert('L'))
    return _png[png]
def center_dark(png,cx,cy,r=1):
    a=_img(png); x,y=int(round(cx)),int(round(cy))
    return int((a[y-r:y+r+1,x-r:x+r+1]<100).sum())>=4
def classify(pdf,png,box):
    x0,y0,x1,y1=box; out=[]
    with pdfplumber.open(pdf) as p:
        for cv in p.pages[0].curves:
            w=cv['width']*2; h=cv['height']*2
            if abs(w-h)>2 or not (10<=w<=45): continue
            cx=(cv['x0']+1296)*2+w/2; cy=(cv['top']-864)*2+h/2
            if not (x0<cx<x1 and y0<cy<y1): continue
            if any(abs(cx-o[1])<4 and abs(cy-o[2])<4 for o in out): continue
            col=cv.get('non_stroking_color'); fill=cv.get('fill')
            white=fill and col in ((1.0,1.0,1.0),(1,1,1),[1,1,1],(1.0,),[1.0])
            if not white: kind='BG'
            elif 33<=w<=38: kind='DL36'   # B 12in. surface downlight (bold ring = 12in. at 1/4in.; E-30x tag B)
            else: kind='PEND' if center_dark(png,cx,cy) else 'DL'
            out.append([kind,round(cx),round(cy),round(w)])
    return out
def obstructions(pdf,png,box):
    from fixtures import diffusers
    cl=classify(pdf,png,box)
    return [['C',x,y,w] for k,x,y,w in cl if k in ('PEND','FAN')]+[list(d) for d in diffusers(pdf,box)], cl
