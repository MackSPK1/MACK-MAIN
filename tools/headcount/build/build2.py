import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys, io
sys.path.insert(0,C4+'build')
from heads import U as U0, QTY, QNOTE, ROD, NOTES
import json
SOLV=json.load(open(C4+'fx/solved.json'))
COM=json.load(open(C4+'fx/commons_solved.json'))
U={u:dict(sheet=U0[u]['sheet'],pts=[tuple(p[:3]) for p in SOLV[u]['pts']]) for u in U0}
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color, red, black, white
from pypdf import PdfReader, PdfWriter, Transformation
SRC=C4+'src/'
OUT=sys.argv[1]
W,H=2592,1728
RED=Color(0.85,0,0); ORG=Color(0.95,0.45,0); GRN=Color(0,0.55,0); MAG=Color(0.75,0,0.75); BLUE=Color(0,0.25,0.8)
STAMP='ESTIMATING BACKUP - NOT A DESIGN - INTERNAL'
def P(x,y): return x/2.0, H-y/2.0
def stamp(c, sheet):
    c.setFillColor(RED); c.setFont('Helvetica-Bold',22)
    c.drawString(60, H-42, STAMP)
    c.setFont('Helvetica',12); c.setFillColor(black)
    c.drawString(60, H-60, 'Mack Plumbing & Fire Suppression - Commerce IV - Head Count Markup 12/6/26 Rev 3 - '+sheet+' - locations approximate')
def head(c,x,y,t):
    X,Y=P(x,y); r=7
    if t=='F':
        c.setStrokeColor(ORG); c.setFillColor(ORG); c.setLineWidth(1.6); c.setDash()
        c.circle(X,Y,r,stroke=1,fill=0); c.circle(X,Y,2,stroke=0,fill=1)
        c.setFont('Helvetica-Bold',11); c.drawString(X+r+2,Y-4,'F')
    elif t=='D':
        c.setStrokeColor(GRN); c.setFillColor(GRN); c.setLineWidth(1.6); c.setDash()
        c.circle(X,Y,r,stroke=1,fill=0); c.circle(X,Y,2,stroke=0,fill=1)
        c.setFont('Helvetica-Bold',11); c.drawString(X+r+2,Y-4,'D')
    elif t in 'PI':
        c.setStrokeColor(RED); c.setFillColor(RED); c.setLineWidth(1.6); c.setDash()
        c.circle(X,Y,r,stroke=1,fill=0); c.circle(X,Y,2,stroke=0,fill=1)
        if t=='I':
            c.setFont('Helvetica-Bold',11); c.drawString(X+r+2,Y-4,'I')
    elif t=='Q':
        c.setStrokeColor(MAG); c.setFillColor(MAG); c.setLineWidth(1.6); c.setDash(3,2)
        c.circle(X,Y,r,stroke=1,fill=0); c.setDash(); c.circle(X,Y,2,stroke=0,fill=1)
        c.setFont('Helvetica-Bold',9); c.drawString(X+r+2,Y-3,'MAYBE')
    elif t=='M':
        c.setStrokeColor(MAG); c.setFillColor(MAG); c.setLineWidth(1.6); c.setDash()
        p=c.beginPath(); p.arc(X-r,Y-r,X+r,Y+r,0,180); p.close(); c.drawPath(p,stroke=1,fill=0)
        c.setFont('Helvetica-Bold',10); c.drawString(X+r+2,Y-4,'D?')
def legend(c,x0,y0):
    c.setFillColor(white); c.setStrokeColor(black); c.setLineWidth(1); c.setDash()
    c.rect(x0,y0-195,400,195,fill=1)
    c.setFillColor(black); c.setFont('Helvetica-Bold',13); c.drawString(x0+8,y0-18,'MACK HEAD LEGEND (estimating)')
    rows=[('P','Pendent, wet'),('I','Pendent, INTERMEDIATE temp (laundry)'),('F','Pendent added ONLY to stay 3 ft off a pendant/fan/diffuser'),
          ('D','Dry pendent (VicFlex) - canopy/overhang 4 ft+'),('M','Dry sidewall, balcony - MAYBE (Alt A1)'),('Q','Pendent - MAYBE')]
    for i,(t,s) in enumerate(rows):
        yy=y0-42-i*24; head(c,(x0+20)*2,(H-yy)*2,t)
        c.setFillColor(black); c.setFont('Helvetica',11); c.drawString(x0+80,yy-4,s)
    c.setFont('Helvetica-Oblique',9); c.drawString(x0+8,y0-188,'Units 16x16 (8 ft off wall); commons LH 14x14 (7 ft); 3 ft off pendants/fans/diffusers.')
def unitbox(c,u,d):
    pts=d['pts']; n={k:sum(1 for p in pts if p[2]==k) for k in 'PIMQF'}
    x0,y0=60,H-75
    b=n["P"]+n["I"]+n["F"]
    lines=[f'UNIT {u} - HEAD COUNT (Rev 3, 12/6)', f'Pendent (std): {n["P"]}', f'Pendent (intermediate): {n["I"]}',
           f'BASE PER UNIT: {b}   (incl. {n["F"]} F = fixture-clearance heads)', f'Maybe - dry sidewall (balcony): {n["M"]}', f'Without F heads: {b-n["F"]}',
           f'Unit qty (G-110): {QTY[u]}  ({QNOTE[u]})', f'Base heads this type: {b*QTY[u]}']
    if u in ROD: lines.append(f'Rod takeoff: {ROD[u]} per unit')
    lines += [x for x in NOTES.get(u,[]) if 'MAYBE' not in x and '2 heads each' not in x]
    lines += [f'!3ft: {n.split(":")[0]} - too small to clear its pendant/diffuser. Rod call.' for n in SOLV[u]['notes']]
    lines += ['Drywall ceiling assumed per RFI 19 (GYP-1, 9\'-0").','Heads 3 ft (2.75 ft tol.) off island pendants + diffusers;','  surface downlights (A1/B per E-001) NOT obstructions.','8 ft max off walls; 6 ft min between heads in a space.']
    h=22*len(lines)+16
    c.setFillColor(white); c.setStrokeColor(BLUE); c.setLineWidth(2); c.setDash(); c.rect(x0,y0-h,530,h,fill=1)
    c.setFillColor(BLUE)
    for i,s in enumerate(lines):
        bold = i in (0,3,7); c.setFont('Helvetica-Bold' if bold else 'Helvetica', 14 if i==0 else 12)
        if s.startswith('PLAN QUALITY'): c.setFillColor(RED); c.setFont('Helvetica-Bold',13)
        c.drawString(x0+10,y0-24-i*22,s); c.setFillColor(BLUE)
    legend(c,x0,y0-h-12)
def tag(c,x,y,s,flag):
    X,Y=P(x,y); X+=30; Y+=4
    col={'OH':Color(0.9,0.45,0),'X':Color(0.4,0.4,0.4),'M':MAG,'V':BLUE}.get(flag,BLUE)
    c.setFont('Helvetica-Bold',9); w=c.stringWidth(s,'Helvetica-Bold',9)+8
    c.setFillColor(white); c.setStrokeColor(col); c.setLineWidth(1.2); c.setDash() if flag!='OH' else c.setDash(4,2)
    c.roundRect(X,Y-3,w,14,3,fill=1,stroke=1); c.setFillColor(col); c.drawString(X+4,Y+1,s)
    c.setDash()
    if flag=='OH':
        c.setStrokeColor(col); c.setLineWidth(2); c.setDash(6,3); c.circle(P(x,y)[0]+10,P(x,y)[1],55,stroke=1,fill=0); c.setDash()
def commonbox(c,title,lines):
    x0,y0=60,H-75; h=22*len(lines)+40
    c.setFillColor(white); c.setStrokeColor(BLUE); c.setLineWidth(2); c.setDash(); c.rect(x0,y0-h,600,h,fill=1)
    c.setFillColor(BLUE); c.setFont('Helvetica-Bold',15); c.drawString(x0+10,y0-24,title)
    for i,s in enumerate(lines):
        c.setFont('Helvetica',13)
        if 'OH' in s or 'PLAN' in s: c.setFillColor(Color(0.9,0.45,0))
        c.drawString(x0+10,y0-48-i*22,s); c.setFillColor(BLUE)
def overlay(fn):
    b=io.BytesIO(); c=canvas.Canvas(b,pagesize=(W,H)); fn(c); c.save(); b.seek(0); return PdfReader(b).pages[0]
from need import need
if __name__=='__main__': need([SRC+d['sheet']+'.pdf' for d in U.values()]+[SRC+'A-601.pdf',SRC+'A-603.pdf'],'markup build')
def merged(srcfile, fn):
    pg=PdfReader(SRC+srcfile+'.pdf').pages[0]
    ov=overlay(fn); pg.merge_transformed_page(ov, Transformation().translate(-1296,-864)); return pg
w=PdfWriter()
for cp in PdfReader(sys.argv[2]).pages: w.add_page(cp)
from commons2 import F1 as R1, TYP as RT
from commons import F1 as OLD1
def roomtags(c,rooms,summ):
    for name,haz,t,n,nb,flags in summ:
        rects=rooms[name][0]; r=max(rects,key=lambda q:(q[2]-q[0])*(q[3]-q[1]))
        cx=(r[0]+r[2])/2; cy=(r[1]+r[3])/2
        lab=f'{name}: {n}' + (' DRY' if t=='D' else '') + (' MAYBE' if t=='Q' else '') + (f' ({n-nb}F)' if n>nb and t=='P' else '') + (' !3ft' if 'NOCLEAR' in flags else '')
        flag='OH' if haz=='OH' else ('M' if t=='Q' else ('V' if t=='D' else ''))
        tag(c,cx-60,cy-40,lab,flag)
def tot(summ,t): return sum(s[3] for s in summ if s[2]==t)
def f1(c):
    stamp(c,'A-601 FLOOR 1 RCP')
    summ=COM['A-601']['summary']
    for x,y,t,nm in COM['A-601']['pts']: head(c,x,y,t)
    roomtags(c,R1,summ)
    for x,y,s_,f in OLD1:
        if f=='X': tag(c,x,y,s_,f)
    commonbox(c,f'FLOOR 1 COMMONS - {tot(summ,"P")+tot(summ,"F")} WET + {tot(summ,"D")} DRY (canopies)',[
     'Light hazard 14x14 (7 ft off wall). Drywall per RFI 19. No lights/','  diffusers shown on this RCP (first floor under separate cover).',
     f'DRY: N + S entry canopies, overhang 4 ft+ = {tot(summ,"D")} dry pendents (VicFlex).',
     f'MAYBE: Fire Command Center 106 - {tot(summ,"Q")} heads (not in base).','OH? Packages 105 - OH 130 sf / 15 ft assumed, Rod to confirm.',
     'Vestibules: dry pendents if unheated - field check.','Amenities 130: no ceiling shown - GYP assumed, heads carried.',
     'NOT COUNTED: future tenant shells 140/150/160/170,','  elevator shafts/pits, stairs (Rod 18).'])
    legend(c,700,H-75)
w.add_page(merged('A-601',f1))
def f3(c):
    stamp(c,'A-603 TYPICAL FLOOR RCP')
    summ=COM['A-603']['summary']
    for x,y,t,nm in COM['A-603']['pts']: head(c,x,y,t)
    roomtags(c,RT,summ)
    n=tot(summ,'P')+tot(summ,'F')
    commonbox(c,f'TYPICAL FLOOR COMMONS - {n} / FLOOR x 7 (FL 2-8) = {n*7}',[
     'Rev 3: corridor lights are surface downlights and strips - not',' obstructions (Rod 12/6). Only diffusers kept 3 ft clear. No F heads.',
     'Room outlines/names approx. (commons drawn over gray units;','  names from A-102). A-603 = FL 3-8; FL 2 (A-602) assumed same.',
     'OH? Trash 219/225 - OH 130 sf / 15 ft assumed. Chute heads not counted.',
     'NOT COUNTED: abandoned elev #1/#2, supply/return shafts, stairs.','Rod takeoff: 189 for floors 2-8 (matches).'])
    legend(c,700,H-75)
w.add_page(merged('A-603',f3))
for u,d in U.items():
    def fu(c,u=u,d=d):
        stamp(c,'UNIT '+u)
        for x,y,t in d['pts']: head(c,x,y,t)
        unitbox(c,u,d)
    w.add_page(merged(d['sheet'],fu))
w.add_metadata({'/Title':'Mack Bids - Commerce IV - Head Count Markup 2026-12-06 Rev 3','/Author':'Mack Plumbing & Fire Suppression (estimating)'})
for _pg in w.pages: _pg.compress_content_streams(level=9)
w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
with open(OUT,'wb') as f: w.write(f)
print('pages',len(w.pages))
