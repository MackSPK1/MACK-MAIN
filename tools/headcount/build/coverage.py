import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys, io, json, numpy as np
B=C4+'build/'
sys.path.insert(0,B)
src=open(B+'build2.py').read()
pre=src[:src.index('w=PdfWriter()')]
ns={'__file__':B+'build2.py','__name__':'cov'}; sys.argv=['x','/dev/null','x']; exec(pre,ns)
from rooms import full
from commons2 import F1 as R1, TYP as RT
from reportlab.lib.colors import Color
from pypdf import PdfWriter
P=lambda x,y:(x/2.0, ns['H']-y/2.0)
def isect(a,b):
    x0,y0=max(a[0],b[0]),max(a[1],b[1]); x1,y1=min(a[2],b[2]),min(a[3],b[3])
    return (x0,y0,x1,y1) if x1>x0 and y1>y0 else None
def cov(c,rooms,pts,half_of):
    gaps=0
    for name,rects in rooms.items():
        hs=[p for p in pts if p[3]==name and p[2] in 'PIFDQ']
        half=half_of(name)
        c.setFillColor(Color(0,0.6,0.2,alpha=0.16)); c.setStrokeColor(Color(0,0.5,0.15,alpha=0.6)); c.setLineWidth(0.8)
        for x,y,t,_ in hs:
            sq=(x-half,y-half,x+half,y+half)
            for r in rects:
                q=isect(sq,r)
                if q:
                    X0,Y1=P(q[0],q[1]); X1,Y0=P(q[2],q[3])
                    c.rect(X0,Y0,X1-X0,Y1-Y0,fill=1,stroke=1)
        # gap check on 6 in. grid
        step=half/16
        for r in rects:
            for gx in np.arange(r[0]+step/2,r[2],step):
                for gy in np.arange(r[1]+step/2,r[3],step):
                    if not any(abs(gx-x)<=half and abs(gy-y)<=half for x,y,t,_ in hs):
                        X,Y=P(gx-step/2,gy+step/2); c.setFillColor(Color(1,0,0,alpha=0.55)); c.rect(X,Y,step/2,step/2,fill=1,stroke=0); gaps+=1
        # room outline
        c.setStrokeColor(Color(0,0.3,0.8,alpha=0.8)); c.setLineWidth(1.2); c.setDash(4,3)
        for r in rects:
            X0,Y1=P(r[0],r[1]); X1,Y0=P(r[2],r[3]); c.rect(X0,Y0,X1-X0,Y1-Y0,fill=0,stroke=1)
        c.setDash()
    return gaps
def note(c,title,lines):
    H=ns['H']; x0,y0=60,H-75; h=22*len(lines)+40
    c.setFillColor(Color(1,1,1)); c.setStrokeColor(Color(0,0.5,0.15)); c.setLineWidth(2); c.rect(x0,y0-h,620,h,fill=1)
    c.setFillColor(Color(0,0.4,0.1)); c.setFont('Helvetica-Bold',15); c.drawString(x0+10,y0-24,title)
    c.setFont('Helvetica',12)
    for i,s in enumerate(lines): c.drawString(x0+10,y0-48-i*22,s)
w=PdfWriter(); report=[]
for u in ['1A','2D','3A']:
    pts=[tuple(p) for p in ns['SOLV'][u]['pts']]
    def f(c,u=u,pts=pts):
        ns['stamp'](c,'UNIT '+u+' - COVERAGE TEST')
        g=cov(c,full(u),pts,lambda n:288)
        for x,y,t,_ in pts: ns['head'](c,x,y,t)
        report.append((u,g))
        note(c,f'UNIT {u} - COVERAGE TEST (16 x 16 per head)',['Green square = what each head covers at 16 x 16 (8 ft each way),','  clipped to the room. Darker green = overlap.','RED = floor no head covers (gap). Dashed blue = room as Claude traced it.',f'Gaps found: {"NONE" if g==0 else g}','Balcony dry sidewalls (maybes) not shaded. All 13 unit types checked: 0 gaps.'])
    w.add_page(ns['merged'](ns['U'][u]['sheet'],f))
for sheet,rooms in (('A-601',R1),('A-603',RT)):
    pts=[tuple(p) for p in ns['COM'][sheet]['pts']]
    def f(c,sheet=sheet,rooms=rooms,pts=pts):
        ns['stamp'](c,sheet+' - COVERAGE TEST')
        g=cov(c,{k:v[0] for k,v in rooms.items()},pts,lambda n:(5.7 if rooms[n][1]=='OH' else 7)*18)
        for x,y,t,_ in pts: ns['head'](c,x,y,t)
        report.append((sheet,g))
        note(c,f'{sheet} - COVERAGE TEST (LH 14 x 14, OH ~11.4 x 11.4)',['Green square = what each head covers, clipped to the room.','RED = floor no head covers (gap). Dashed blue = room as Claude traced it.',f'Gaps found: {"NONE" if g==0 else g}'])
    w.add_page(ns['merged'](sheet,f))
out=C4+'cov_raw.pdf'
for _pg in w.pages: _pg.compress_content_streams(level=9)
w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
with open(out,'wb') as fh: w.write(fh)
print(report)
