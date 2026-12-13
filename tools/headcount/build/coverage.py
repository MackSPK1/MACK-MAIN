import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys, io, json, numpy as np
ARGV=sys.argv[:]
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
THROW=2**0.5  # circle radius = half-spacing x sqrt 2: just reaches the corners of the listed square
CIRC=os.environ.get('COV_CIRCLE','1')!='0'   # COV_CIRCLE=0: squares only
def isect(a,b):
    x0,y0=max(a[0],b[0]),max(a[1],b[1]); x1,y1=min(a[2],b[2]),min(a[3],b[3])
    return (x0,y0,x1,y1) if x1>x0 and y1>y0 else None
def cov(c,rooms,pts,half_of):
    """Default (Rod, Dec 8): green = listed square per head, clipped to the room; red cells = gaps
    against the listed square (the code test). Optional faint dashed circle at half-spacing x sqrt 2
    (corner reach), clipped to the room - a visual only, never credited. Returns (square_gaps, circle_gaps)."""
    gaps=0; cgaps=0
    for name,rects in rooms.items():
        hs=[p for p in pts if p[3]==name and p[2] in 'PIFDQ']
        half=half_of(name); R=half*THROW
        c.setFillColor(Color(0,0.6,0.2,alpha=0.16)); c.setStrokeColor(Color(0,0.5,0.15,alpha=0.6)); c.setLineWidth(0.8)
        for x,y,t,_ in hs:
            sq=(x-half,y-half,x+half,y+half)
            for r in rects:
                q=isect(sq,r)
                if q:
                    X0,Y1=P(q[0],q[1]); X1,Y0=P(q[2],q[3]); c.rect(X0,Y0,X1-X0,Y1-Y0,fill=1,stroke=1)
        if CIRC:
            for x,y,t,_ in hs:
                c.saveState(); cp=c.beginPath()
                for r in rects:
                    X0,Y1=P(r[0],r[1]); X1,Y0=P(r[2],r[3]); cp.rect(X0,Y0,X1-X0,Y1-Y0)
                c.clipPath(cp,stroke=0,fill=0,fillMode=0)
                X,Y=P(x,y); c.setStrokeColor(Color(0,0.45,0.15,alpha=0.45)); c.setLineWidth(0.7); c.setDash(5,4)
                c.circle(X,Y,R/2.0,fill=0,stroke=1); c.restoreState()
        # gap check on a half/16 grid (6 in. in units)
        step=half/16
        for r in rects:
            for gx in np.arange(r[0]+step/2,r[2],step):
                for gy in np.arange(r[1]+step/2,r[3],step):
                    if not any((gx-x)**2+(gy-y)**2<=R*R for x,y,t,_ in hs): cgaps+=1
                    if not any(abs(gx-x)<=half and abs(gy-y)<=half for x,y,t,_ in hs):
                        X,Y=P(gx-step/2,gy+step/2); c.setFillColor(Color(1,0,0,alpha=0.55)); c.rect(X,Y,step/2,step/2,fill=1,stroke=0); gaps+=1
        # room outline
        c.setStrokeColor(Color(0,0.3,0.8,alpha=0.8)); c.setLineWidth(1.2); c.setDash(4,3)
        for r in rects:
            X0,Y1=P(r[0],r[1]); X1,Y0=P(r[2],r[3]); c.rect(X0,Y0,X1-X0,Y1-Y0,fill=0,stroke=1)
        c.setDash()
    return gaps,cgaps
def note(c,title,lines):
    H=ns['H']; x0,y0=60,H-75; h=22*len(lines)+40
    c.setFillColor(Color(1,1,1)); c.setStrokeColor(Color(0,0.5,0.15)); c.setLineWidth(2); c.rect(x0,y0-h,620,h,fill=1)
    c.setFillColor(Color(0,0.4,0.1)); c.setFont('Helvetica-Bold',15); c.drawString(x0+10,y0-24,title)
    c.setFont('Helvetica',12)
    for i,s in enumerate(lines): c.drawString(x0+10,y0-48-i*22,s)
# --restamp OLD.pdf: strip the old overlay from an existing coverage PDF and draw this one on it
# (for when the plan sheets aren't in src/). Pages must be in the order below.
import re
from pypdf import PdfReader
RS=ARGV[ARGV.index('--restamp')+1] if '--restamp' in ARGV else None
_old=iter(PdfReader(RS).pages) if RS else None
def page(sheet,fn):
    if not RS:
        from need import need; need([C4+'src/'+sheet+'.pdf'],'coverage build (or use --restamp OLD.pdf)')
        return ns['merged'](sheet,fn)
    from pypdf.generic import ContentStream
    from reportlab.pdfgen import canvas as _cv
    pg=next(_old); data=pg.get_contents().get_data()
    i=[m.start() for m in re.finditer(rb'q\s+1 0(\.0)? 0(\.0)? 1 -1296 -864 cm',data)][-1]
    cs=ContentStream(None,pg.pdf); cs.set_data(data[:i]); pg.replace_contents(cs)
    b=io.BytesIO(); cc=_cv.Canvas(b,pagesize=(ns['W'],ns['H'])); fn(cc); cc.save(); b.seek(0)
    from pypdf import Transformation
    pg.merge_transformed_page(PdfReader(b).pages[0],Transformation().translate(-1296,-864)); return pg
# SOLV=fx/solved_rev4.json REV='Rev 4 DRAFT 12/8/26': draw a re-solve instead of Rev 3, with fixture clearance zones
SOLVF=os.environ.get('SOLV'); REV=os.environ.get('REV')
if SOLVF: ns['SOLV']=json.load(open(os.path.join(C4,SOLVF)))
if REV:
    def _stamp(c,sheet):
        c.setFillColor(ns['RED']); c.setFont('Helvetica-Bold',22); c.drawString(60,ns['H']-42,ns['STAMP'])
        c.setFont('Helvetica',12); c.setFillColor(Color(0,0,0))
        c.drawString(60,ns['H']-60,'Mack Plumbing & Fire Suppression - Commerce IV - Head Count Markup '+REV+' - '+sheet+' - locations approximate')
    ns['stamp']=_stamp
def clear_zones(c,fx):
    # Rev 4 'E' fixtures: dashed orange = keep-out (fixture grown by its clearance, to the edge)
    c.saveState(); c.setStrokeColor(Color(0.95,0.45,0,alpha=0.9)); c.setLineWidth(1); c.setDash(3,2)
    for f in fx:
        if f[0]!='E': continue
        X,Y=P(f[1],f[2]); w=f[3]/2+f[5]; h=f[4]/2+f[5]   # half sizes, px
        c.roundRect(X-w/2,Y-h/2,w,h,f[5]/2,stroke=1,fill=0)
    c.restoreState()
w=PdfWriter(); report=[]
UNITS=os.environ.get('COV_UNITS','1A,2D,3A').split(',') if os.environ.get('COV_UNITS')!='all' else list(ns['U'])
for u in [x for x in UNITS if x in ns['SOLV']]:
    pts=[tuple(p) for p in ns['SOLV'][u]['pts']]
    def f(c,u=u,pts=pts):
        ns['stamp'](c,'UNIT '+u+' - COVERAGE TEST')
        g,cg=cov(c,full(u),pts,lambda n:288)
        if REV: clear_zones(c,[f for f in ns['SOLV'][u]['fx'] if any(r[0]-60<f[1]<r[2]+60 and r[1]-60<f[2]<r[3]+60 for rr in full(u).values() for r in rr)])
        for x,y,t,_ in pts: ns['head'](c,x,y,t)
        report.append((u,g,cg))
        note(c,f'UNIT {u} - COVERAGE TEST (16 x 16 listed per head)',['Green square = each head\'s listed coverage, 16 x 16 (8 ft each way), clipped to the room.','  Darker green = overlap. RED = floor outside every square (gap).']+(['Dashed green circle = 11.3 ft corner reach of the 16 x 16. Visual only, NOT credited.'] if CIRC else [])+['Dashed blue = room as Claude traced it.',f'Gaps (listed square): {"NONE" if g==0 else g}.','Balcony dry sidewalls (maybes) not shaded.']+(['Dashed orange = fixture keep-out (Dec 7 rule: 4 x widest, 36 in. max, to the edge).','Orange F = head added to clear a fixture.'] if REV else [])+[f'!! {n}' for n in ns['SOLV'][u].get('notes',[]) if 'Rod call' in n]+[n for n in ns['SOLV'][u].get('notes',[]) if 'small closet rule' in n])
    w.add_page(page(ns['U'][u]['sheet'],f))
for sheet,rooms in (('A-601',R1),('A-603',RT)):
    pts=[tuple(p) for p in ns['COM'][sheet]['pts']]
    def f(c,sheet=sheet,rooms=rooms,pts=pts):
        ns['stamp'](c,sheet+' - COVERAGE TEST')
        g,cg=cov(c,{k:v[0] for k,v in rooms.items()},pts,lambda n:(5.7 if rooms[n][1]=='OH' else 7)*18)
        for x,y,t,_ in pts: ns['head'](c,x,y,t)
        report.append((sheet,g,cg))
        note(c,f'{sheet} - COVERAGE TEST (LH 14 x 14, OH ~11.4 x 11.4)',['Green square = what each head covers, clipped to the room. Darker green = overlap.']+(['Dashed green circle = corner reach (LH 9.9 ft, OH 8.1 ft). Visual only, NOT credited.'] if CIRC else [])+['RED = floor no head covers (gap). Dashed blue = room as Claude traced it.',f'Gaps (listed square): {"NONE" if g==0 else g}.'])
    w.add_page(page(sheet,f))
out=ARGV[ARGV.index('--out')+1] if '--out' in ARGV else C4+'cov_raw.pdf'
for _pg in w.pages: _pg.compress_content_streams(level=9)
w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
with open(out,'wb') as fh: w.write(fh)
print(report)
