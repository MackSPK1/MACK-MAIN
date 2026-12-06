import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys, io
sys.path.insert(0,C4+'build')
from heads import U, QTY, QNOTE, ROD, NOTES
from commons import F1, F1_EXTRA, TYP
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color, red, black, white
from pypdf import PdfReader, PdfWriter, Transformation
SRC=C4+'src/'
OUT=sys.argv[1]
W,H=2592,1728
RED=Color(0.85,0,0); MAG=Color(0.75,0,0.75); BLUE=Color(0,0.25,0.8)
STAMP='ESTIMATING BACKUP - NOT A DESIGN - INTERNAL'
def P(x,y): return x/2.0, H-y/2.0
def stamp(c, sheet):
    c.setFillColor(RED); c.setFont('Helvetica-Bold',22)
    c.drawString(60, H-42, STAMP)
    c.setFont('Helvetica',12); c.setFillColor(black)
    c.drawString(60, H-60, 'Mack Plumbing & Fire Suppression - Commerce IV - Head Count Markup 12/6/26 - '+sheet+' - locations approximate')
def head(c,x,y,t):
    X,Y=P(x,y); r=7
    if t in 'PI':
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
    c.rect(x0,y0-150,370,150,fill=1)
    c.setFillColor(black); c.setFont('Helvetica-Bold',13); c.drawString(x0+8,y0-18,'MACK HEAD LEGEND (estimating)')
    rows=[('P','Pendent, std. response, quick response (wet)'),('I','Pendent, INTERMEDIATE temp (laundry/mech)'),
          ('M','Dry sidewall, balcony - MAYBE (Alt A1)'),('Q','Extra pendent - MAYBE (borderline spacing)')]
    for i,(t,s) in enumerate(rows):
        yy=y0-42-i*24; head(c,(x0+20)*2,(H-yy)*2,t)
        c.setFillColor(black); c.setFont('Helvetica',11); c.drawString(x0+80,yy-4,s)
    c.setFont('Helvetica-Oblique',9); c.drawString(x0+8,y0-142,'Upright: none carried in units/commons. Spacing: units 16x16, commons LH 14x14.')
def unitbox(c,u,d):
    pts=d['pts']; n={k:sum(1 for p in pts if p[2]==k) for k in 'PIMQ'}
    x0,y0=60,H-75
    lines=[f'UNIT {u} - HEAD COUNT', f'Pendent (std): {n["P"]}', f'Pendent (intermediate): {n["I"]}',
           f'BASE PER UNIT: {n["P"]+n["I"]}', f'Maybe - dry sidewall (balcony): {n["M"]}', f'Maybe - extra pendent: {n["Q"]}',
           f'Unit qty (G-110): {QTY[u]}  ({QNOTE[u]})', f'Base heads this type: {(n["P"]+n["I"])*QTY[u]}']
    if u in ROD: lines.append(f'Rod takeoff: {ROD[u]} per unit')
    lines += NOTES.get(u,[])
    lines += ['Drywall ceiling assumed per RFI 19 (GYP-1, 9\'-0").','Closets carry heads - NFPA 13 small-closet exemption','  is hotel/motel units only [VERIFY]. Baths over 55 sf.']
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
def merged(srcfile, fn):
    pg=PdfReader(SRC+srcfile+'.pdf').pages[0]
    ov=overlay(fn); pg.merge_transformed_page(ov, Transformation().translate(-1296,-864)); return pg
w=PdfWriter()
for cp in PdfReader(sys.argv[2]).pages: w.add_page(cp)
def f1(c):
    stamp(c,'A-601 FLOOR 1 RCP'); 
    for x,y,s,f in F1: tag(c,x,y,s,f)
    commonbox(c,'FLOOR 1 COMMONS - 56 BASE HEADS (count tags at room no.)',[
     'Light hazard 14x14 (7 ft off wall). Drywall per RFI 19.','Includes east vestibule: 1 (not tagged on sheet).',
     'MAYBE: Fire Command Center 106 - 2 heads (not in 56).','OH? Packages 105 - spacing per OH, Rod to confirm.',
     'Vestibules: dry pendents if unheated - field check.','NOT COUNTED: future tenant shells 140/150/160/170','  ("all first floor work under separate cover - future").',
     'NOT COUNTED: elevator shafts/pits, stairs (Rod 18).'])
    legend(c,690,H-75)
w.add_page(merged('A-601',f1))
def f3(c):
    stamp(c,'A-603 TYPICAL FLOOR RCP')
    for x,y,s,f in TYP: tag(c,x,y,s,f)
    commonbox(c,'TYPICAL FLOOR COMMONS - 28 / FLOOR x 7 (FL 2-8) = 196',[
     'Room nos. read off A-102 (RCP has few tags) - tags approx.','A-603 = floors 3-8. Floor 2 (A-602) assumed same - check.',
     'OH? Trash 219 / 225 - OH spacing 130 sf / 15 ft assumed,','  Rod to confirm. Trash chute heads not counted - check.',
     'NOT COUNTED: abandoned elev #1/#2, supply/return shafts.','Rod takeoff: 189 for floors 2-8.'])
    legend(c,690,H-75)
w.add_page(merged('A-603',f3))
for u,d in U.items():
    def fu(c,u=u,d=d):
        stamp(c,'UNIT '+u)
        for x,y,t in d['pts']: head(c,x,y,t)
        unitbox(c,u,d)
    w.add_page(merged(d['sheet'],fu))
w.add_metadata({'/Title':'Mack Bids - Commerce IV - Head Count Markup 2026-12-06','/Author':'Mack Plumbing & Fire Suppression (estimating)'})
with open(OUT,'wb') as f: w.write(f)
print('pages',len(w.pages))
