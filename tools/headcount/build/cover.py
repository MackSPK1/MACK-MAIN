import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys
sys.path.insert(0,C4+'build')
from heads import U, QTY, QNOTE, ROD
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
rows=[['Unit','Pend std','Pend int (I)','Base / unit','Maybe dry SW','Maybe pend','Qty (G-110)','Qty basis','Base total','Maybe SW total','Maybe pend total','Rod / unit']]
T=dict(P=0,I=0,M=0,Q=0,base=0)
for u,d in U.items():
    n={k:sum(1 for p in d['pts'] if p[2]==k) for k in 'PIMQ'}; q=QTY[u]; b=n['P']+n['I']
    T['P']+=n['P']*q; T['I']+=n['I']*q; T['M']+=n['M']*q; T['Q']+=n['Q']*q; T['base']+=b*q
    rows.append([u,n['P'],n['I'],b,n['M'],n['Q'],q,QNOTE[u],b*q,n['M']*q,n['Q']*q,ROD.get(u,'')])
rows.append(['UNITS',T['P'],T['I'],'','','',sum(QTY.values()),'',T['base'],T['M'],T['Q'],'1,273 total'])
F1=56; TYP=196
story=[Paragraph('Mack Bids: Commerce IV - Head Count Markup',H1),
 Paragraph('Commerce Park 4 Apartments, 23240 Chagrin Blvd, Beachwood OH (GC: Geis). GMP drawings dated 9-25-2026 permit set. Prepared 12/6/26 for the 12/7 bid. Internal estimating backup for the room-by-room head count. Head locations are approximate - this is a count, not a layout.',B),
 Spacer(1,8),Paragraph('Totals by head type',H2)]
tot=[['Area','Pendent std','Pendent intermediate','Base heads','Maybe dry sidewall','Maybe pendent','Rod'],
 ['Units (105)',T['P'],T['I'],T['base'],T['M'],T['Q'],'1,273'],
 ['Floor 1 commons',F1,0,F1,0,'2 (FCC 106)','-'],
 ['Floors 2-8 commons (28 x 7)',TYP,0,TYP,0,0,'189'],
 ['Stairs','not counted','','','','','18 (use Rod)'],
 ['TOTAL (excl. stairs)',T['P']+F1+TYP,T['I'],T['base']+F1+TYP,T['M'],T['Q']+2,'']]
ts=TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,-1),(-1,-1),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9)])
story+=[Table(tot,style=ts),Spacer(1,6),
 Paragraph('Not a blind count on the units: Claude had seen Rod\'s takeoff numbers for 1A, 1B, 1E and 1E-ACC and the unit total before counting. Floor 1 commons were counted blind. Variances: 1B 8 vs 7 (entry and walk-in closet both carried); 1E 11 vs 12; units ~1,218 vs 1,273 (-55); floors 2-8 commons 196 vs 189 (+7).',B),
 Paragraph('Unit multiplier table',H2),Table(rows,style=ts,repeatRows=1),PageBreak(),
 Paragraph('Plan quality warnings',H2)]
for s in ['1E-ACC RCP (A-114A) has no room tags - rooms read off the floor plan.',
 '2C-ACC RCP (A-118A) is an untagged copy of 2C ("Copy 1") - accessible changes not shown; 2C count used.',
 'No separate RCPs for 2nd-floor variants (1A-2ND, 1E-2ND, etc.) - assumed same count as base type (21 units). Balconies on 2nd-floor variants assumed same.',
 '3A-ACC has no sheet - 3A count used.',
 'Typical floor RCP (A-603) has few room tags - common rooms identified from A-102; tag spots approximate.',
 'Floor 1: "all first floor work to be submitted under separate cover (future)" - tenant shells 140/150/160/170 not counted.']:
    story.append(Paragraph('&bull; '+s,B))
story.append(Paragraph('Code items to verify [VERIFY]',H2))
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
 'Bedrooms just over 16 ft (1D, 2D) - 2 heads or an extended-coverage head?']:
    story.append(Paragraph('&#9744; '+s,B))
story.append(Paragraph('Assumptions',H2))
for s in ['NFPA 13 throughout (Type IA, 8 stories + penthouse, high-rise). Existing garage dry systems remain.',
 'Drywall ceilings per RFI 19 (closed).','Spacing: units 16x16 (8 ft off wall) - 18x18 possible with a fire pump but not used; commons light hazard 14x14 (7 ft off wall).',
 'Laundry/mechanical closets in units = intermediate-temp pendent (I).','Borderline items carried as MAYBE per the 7-2 habit (not in base).']:
    story.append(Paragraph('&bull; '+s,B))
doc=SimpleDocTemplate(sys.argv[1],pagesize=landscape(TABLOID),leftMargin=36,rightMargin=36,topMargin=50,bottomMargin=40)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(T)
