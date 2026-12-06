import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys
sys.path.insert(0,C4+'build')
from heads import U as U0, QTY, QNOTE, ROD
import json
SOLV=json.load(open(C4+'fx/solved.json'))
COM=json.load(open(C4+'fx/commons_solved.json'))
U={u:dict(pts=[tuple(p[:3]) for p in SOLV[u]['pts']]) for u in U0}
def tot(summ,t): return sum(x[3] for x in summ if x[2]==t)
S1=COM['A-601']['summary']; ST=COM['A-603']['summary']
F1W=tot(S1,'P')+tot(S1,'F'); F1D=tot(S1,'D'); F1Q=tot(S1,'Q'); TYPN=tot(ST,'P')+tot(ST,'F'); TYPF=tot(ST,'F')
from reportlab.lib.pagesizes import landscape, TABLOID
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
ss=getSampleStyleSheet(); B=ss['BodyText']; B.fontSize=10; B.leading=13
H1=ss['Title']; H2=ss['Heading2']
def footer(c,d):
    c.saveState(); c.setFillColor(colors.red); c.setFont('Helvetica-Bold',14)
    c.drawCentredString(612,770,'ESTIMATING BACKUP - NOT A DESIGN - INTERNAL'); c.setFillColor(colors.black)
    c.setFont('Helvetica',8); c.drawString(36,20,'Mack Bids - Commerce IV - Head Count Markup 2026-12-06 | locations approximate | page %d'%d.page); c.restoreState()
REV=[('Part 1 p.4 (A-601)', 'Packages 105 (orange cloud) - OH at 130 sf/head assumed, 2 heads. OH or not?'), ('Part 1 p.4 (A-601)', 'Fire Command Center 106 (magenta MAYBE) - 2 heads not in base. Carry?'), ('Part 1 p.4 (A-601)', 'Amenities 130 - no ceiling drawn. Drywall assumed, 10 heads carried.'), ('Part 1 p.4 (A-601)', 'Vestibules 102 / 110 / 111 / east - heated? If not, dry pendents.'), ('Part 1 p.4 (A-601)', 'N + S entry canopies (green D) - 2 + 3 dry pendents. Confirm outlines; no overhang shown at W or E entry.'), ('Part 1 p.4 (A-601)', 'Future tenant shells 140/150/160/170 (gray) - not counted. In or out?'), ('Part 1 p.5 (A-603)', '"!3ft" rooms - Storage 224, Storage 221, Room 216, Corridor 217: too small to clear the centered light. Your call.'), ('Part 1 p.5 (A-603)', 'Trash 219 / 225 (orange clouds) - OH assumed. Trash chute heads not counted.'), ('Part 1 p.5 (A-603)', 'Common room outlines/names approximate (drawn over gray units; names from A-102). Confirm rooms.'), ('Part 1 p.5 (A-603)', 'Floor 2 (A-602) assumed same as floors 3-8 (30 heads).'), ('Part 1 p.5 (A-603)', 'Not counted: abandoned elevators #1/#2, supply/return shafts, stairs (use Rod 18).'), ('Part 2 p.6 (1E-ACC)', 'RCP has no room tags - rooms read off the floor plan.'), ('Part 4 p.1 (2C-ACC)', 'RCP is a copy of 2C - accessible changes not shown; 2C layout used.'), ('Part 4 p.3 (3A)', 'Unlabeled space by 4/G-200 tag got 1 head - in the unit? 3A-ACC has no sheet; 3A used.'), ('Part 2 p.3 / Part 3 p.2 / Part 4 p.3', '"!3ft" unit rooms - 1C coat closet, 2A WIC 12, 3A vestibule/closet: too small to clear the light/diffuser. Head carried anyway. Your call.'), ('All units', '2nd-floor variants (21 units) have no RCPs - same count as base type assumed, balconies too.'), ('All units', 'Balconies: 147 maybe dry sidewalls (Alt A1). 3A balcony 14.6 ft = 1 head.'), ('Field / code (next page)', 'Soffits/bulkheads (SOF-1), PT-slab drop beams, lobby/corridor heights; closets and baths 55 sf+ carry heads [VERIFY].')]
rows=[['Unit','Pend std','Pend int (I)','F (fixture)','Base / unit','w/o F','Maybe dry SW','Qty (G-110)','Qty basis','Base total','F total','Maybe SW total','Rod / unit']]
T=dict(P=0,I=0,M=0,F=0,base=0)
for u,d in U.items():
    n={k:sum(1 for p in d['pts'] if p[2]==k) for k in 'PIMF'}; q=QTY[u]; b=n['P']+n['I']+n['F']
    T['P']+=n['P']*q; T['I']+=n['I']*q; T['M']+=n['M']*q; T['F']+=n['F']*q; T['base']+=b*q
    rows.append([u,n['P'],n['I'],n['F'],b,b-n['F'],n['M'],q,QNOTE[u],b*q,n['F']*q,n['M']*q,ROD.get(u,'')])
rows.append(['UNITS',T['P'],T['I'],T['F'],'','','',sum(QTY.values()),'',T['base'],T['F'],T['M'],'1,273 total'])
T['Q']=0
F1=F1W; TYP=TYPN*7
story=[Paragraph('Mack Bids: Commerce IV - Head Count Markup',H1),
 Paragraph('Commerce Park 4 Apartments, 23240 Chagrin Blvd, Beachwood OH (GC: Geis). GMP drawings dated 9-25-2026 permit set. Prepared 12/6/26 for the 12/7 bid. Internal estimating backup for the room-by-room head count. Head locations are approximate - this is a count, not a layout.',B),
 Spacer(1,8),Paragraph('Totals by head type',H2)]
totab=[['Area','Wet pendent (incl. F)','of which F (fixture)','Intermediate','Dry pendent','Base heads','Maybe dry SW','Maybe pendent','Rod'],
 ['Units (105)',T['P']+T['F'],T['F'],T['I'],0,T['base'],T['M'],0,'1,273'],
 ['Floor 1 commons',F1W,tot(S1,'F'),0,F1D,F1W+F1D,0,f'{F1Q} (FCC 106)','-'],
 [f'Floors 2-8 commons ({TYPN} x 7)',TYP,TYPF*7,0,0,TYP,0,0,'189'],
 ['Stairs','not counted','','','','','','','18 (use Rod)'],
 ['TOTAL (excl. stairs)',T['P']+T['F']+F1W+TYP,T['F']+tot(S1,'F')+TYPF*7,T['I'],F1D,T['base']+F1W+F1D+TYP,T['M'],F1Q,'']]
ts=TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,-1),(-1,-1),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9)])
story+=[Table(totab,style=ts),Spacer(1,6),
 Paragraph(f'REV 2 (12/6 evening): every room gap-checked on a 3 in. grid against its head squares - no coverage gaps; the first gap check found thin gaps the solver had missed, now fixed. REV 1 (after Rod review): heads now kept 3 ft off lights and diffusers in the same room (2.75 ft tolerance for plan accuracy), units checked at 16x16 / 8 ft off walls, commons 14x14 / 7 ft, every head drawn on every RCP, dry pendents added under the N and S entry canopies (overhang 4 ft+). Head positions were placed by a coverage solver on traced room outlines, then checked by eye - still approximate. The F column is heads added only to clear fixtures: units {T["base"]} with the rule vs {T["base"]-T["F"]} without. Not a blind count on the units (Claude had seen Rod\'s numbers).',B),
 Paragraph('Unit multiplier table',H2),Table(rows,style=ts,repeatRows=1),PageBreak(),
 Paragraph(f'ROD REVIEW - WHERE TO LOOK ({len(REV)} items)',H2),
 Paragraph('Everything below is also tagged on the sheets. Check the box when settled.',B),
 Table([['','Where','What to check']]+[['[ ]',w,Paragraph(t,B)] for w,t in REV],colWidths=[24,130,900],style=TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9)]),repeatRows=1),
 Paragraph('Plan quality warnings',H2)]
for s in ['1E-ACC RCP (A-114A) has no room tags - rooms read off the floor plan.',
 '2C-ACC RCP (A-118A) is an untagged copy of 2C ("Copy 1") - accessible changes not shown; 2C count used.',
 'No separate RCPs for 2nd-floor variants (1A-2ND, 1E-2ND, etc.) - assumed same count as base type (21 units). Balconies on 2nd-floor variants assumed same.',
 '3A-ACC has no sheet - 3A count used.',
 'Typical floor RCP (A-603) has few room tags - common rooms identified from A-102; tag spots approximate.',
 'Floor 1: "all first floor work to be submitted under separate cover (future)" - tenant shells 140/150/160/170 not counted.']:
    story.append(Paragraph('&bull; '+s,B))
story.append(Paragraph('Code items to verify [VERIFY]',H2))
story.append(Paragraph('&bull; 3 ft rule: NFPA residential-sprinkler obstruction language treats a pendent within 3 ft of the center of a ceiling fan or surface-mounted light as obstructed (then the obstruction rules decide). Mack takeoff rule (Rod 12/6): keep heads 3 ft off lights and diffusers. Edition/section number not confirmed here - popcorn.',B))
for s in ['Closets carry heads: NFPA 13 small-closet exemption (24 sf / 3 ft) read as limited to hotel/motel dwelling units - confirm edition Ohio adopts (NFPA 13-2016/2019?).',
 'Dwelling-unit bathroom exemption (55 sf, noncombustible/limited-combustible, thermal barrier) - most baths here are at or over 55 sf; heads carried.',
 'Balconies: dry sidewalls carried as MAYBE (Alt A1). Rod rule: over 15 ft wide = 2 heads. 3A balcony ~14.6 ft = 1.',
 'OH spacing for Packages 105 and Trash 219/225 assumed 130 sf / 15 ft - Rod to confirm hazard.']:
    story.append(Paragraph('&bull; '+s,B))
story.append(Paragraph('Field-check list for Rod (what the plans don\'t make clear)',H2))
for s in ['Soffits / bulkheads: SOF-1 at balconies and living rooms (2D living tagged SOF-1) - any soffit over 12 in. deep or kitchen bulkheads?',
 'Beams: post-tensioned slab - any drop beams/band beams at unit demising walls or corridors?',
 'Ceiling height changes: all GYP-1 @ 9\'-0" shown; confirm corridors and lobbies (A-601) heights.',
 'Vestibules 102/110/111/east: heated? If not, dry pendents.',
 'Fire Command Center 106: carry 2 heads? (Rod note says carry).',
 'Elevator shafts/pits and machine rooms; trash chute (top and every other floor per NFPA 13) - not counted.',
 'Future tenant shells floor 1 - in or out of our scope?',
 'Rooms where a centered light forces a 2nd head (F heads) - an extended-coverage head or off-center light may save it.','Typical floor rooms marked !3ft (Storage 224/221, Room 216, Corridor 217) - light too close in small room; Rod call.','ACT: no 2x2 grid ceilings found in the common areas on A-601/A-603, so no tile-centering applied. Rule kept for jobs that have ACT.']:
    story.append(Paragraph('&#9744; '+s,B))
story.append(Paragraph('Assumptions',H2))
for s in ['NFPA 13 throughout (Type IA, 8 stories + penthouse, high-rise). Existing garage dry systems remain.',
 'Drywall ceilings per RFI 19 (closed).','Spacing: units 16x16 (8 ft off wall) - 18x18 possible with a fire pump but not used; commons light hazard 14x14 (7 ft off wall).',
 'Laundry/mechanical closets in units = intermediate-temp pendent (I).','Borderline items carried as MAYBE per the 7-2 habit (not in base).']:
    story.append(Paragraph('&bull; '+s,B))
doc=SimpleDocTemplate(sys.argv[1],pagesize=landscape(TABLOID),leftMargin=36,rightMargin=36,topMargin=50,bottomMargin=40)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(T)
