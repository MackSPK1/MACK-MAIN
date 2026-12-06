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
REV=[('Part 1 p.4 (A-601)', 'Packages 105 (orange cloud) - OH at 130 sf/head assumed, 2 heads. OH or not?'), ('Part 1 p.4 (A-601)', 'Fire Command Center 106 (magenta MAYBE) - 2 heads not in base. Carry?'), ('Part 1 p.4 (A-601)', 'Amenities 130 - no ceiling drawn. Drywall assumed, 10 heads carried.'), ('Part 1 p.4 (A-601)', 'Vestibules 102 / 110 / 111 / east - heated? If not, dry pendents.'), ('Part 1 p.4 (A-601)', 'N + S entry canopies (green D) - 2 + 2 dry pendents (Rev 2 had 2 + 3; Rev 3 re-solve covers the S canopy with 2, 0 gaps). Confirm outlines; no overhang shown at W or E entry.'), ('Part 1 p.4 (A-601)', 'Future tenant shells 140/150/160/170 (gray) - not counted. In or out?'), ('Part 1 p.4-5 (A-601/A-603)', 'Heads under 6 ft apart across thin RCP walls: Corridor 113 / Women RR 114 (3.7 ft), Men RR 119 / Janitor 118 / Corridor 117 / Mail 104 (4.7-5.6 ft), Corridor 320 / Storage 224 (3.8 ft), Room by 216 / Corridor 217 (4.7 ft). Walls are there by eye (thin gray lines at 1/8 in.), so the wall exception clears them. Confirm.'), ('Part 1 p.5 (A-603)', 'Trash 219 / 225 (orange clouds) - OH assumed. Trash chute heads not counted.'), ('Part 1 p.5 (A-603)', 'Common room outlines/names approximate (drawn over gray units; names from A-102). Confirm rooms.'), ('Part 1 p.5 (A-603)', 'Floor 2 (A-602) assumed same as floors 3-8 (27 heads). Typical floors now 189 = your 189.'), ('Part 1 p.5 (A-603)', 'Not counted: abandoned elevators #1/#2, supply/return shafts, stairs (use Rod 18).'), ('Units 1D and 3A', 'One F head each (7 + 7 = 14) to stay 3 ft off the kitchen island pendants (type C). Every other unit clears the island with its normal heads.'), ('Units 2C / 2C-ACC', 'Den is open to the entry (no wall): Den head moved 1.5 ft to stay 6 ft from the entry head. Still 1 head.'), ('Units 1A / 1F / 2B / 2C', 'Heads under 6 ft apart through a door opening (Bath/WIC 5.7, Laundry/Hall 5.7, Closet 03/Hall 4.5, M.Bath/M.Bed 5.7). Door in a full-height wall between them: CLEARED, Rod rule Dec 6 (doors count as walls, assume closed). No action.'), ('Part 2 (1E-ACC)', 'RCP has no room tags - rooms read off the floor plan.'), ('Part 4 (2C-ACC)', 'RCP is a copy of 2C - accessible changes not shown; 2C layout used.'), ('Part 4 (3A)', 'Unlabeled space by 4/G-200 tag got 1 head - in the unit? 3A-ACC has no sheet; 3A used.'), ('All units', '2nd-floor variants (21 units) have no RCPs - same count as base type assumed, balconies too.'), ('All units', 'Balconies: 147 maybe dry sidewalls (Alt A1). 3A balcony 14.6 ft = 1 head.'), ('Code (next page)', 'SURFACE LIGHTS: residential obstruction text reads against the house rule. If it holds, add back heads around A1/B downlights (Rev 2 carried 238 more unit heads that way). Bid risk - Phase A register.'), ('Field / code (next page)', 'Soffits/bulkheads (SOF-1), PT-slab drop beams, lobby/corridor heights; closets and baths 55 sf+ carry heads [VERIFY].')]
rows=[['Unit','Pend std','Pend int (I)','F (fixture)','Base / unit','w/o F','Maybe dry SW','Qty (G-110)','Qty basis','Base total','F total','Maybe SW total','Rod / unit']]
T=dict(P=0,I=0,M=0,F=0,base=0)
for u,d in U.items():
    n={k:sum(1 for p in d['pts'] if p[2]==k) for k in 'PIMF'}; q=QTY[u]; b=n['P']+n['I']+n['F']
    T['P']+=n['P']*q; T['I']+=n['I']*q; T['M']+=n['M']*q; T['F']+=n['F']*q; T['base']+=b*q
    rows.append([u,n['P'],n['I'],n['F'],b,b-n['F'],n['M'],q,QNOTE[u],b*q,n['F']*q,n['M']*q,ROD.get(u,'')])
rows.append(['UNITS',T['P'],T['I'],T['F'],'','','',sum(QTY.values()),'',T['base'],T['F'],T['M'],'1,273 total'])
T['Q']=0
F1=F1W; TYP=TYPN*7
story=[Paragraph('Mack Bids: Commerce IV - Head Count Markup (Rev 3)',H1),
 Paragraph('Commerce Park 4 Apartments, 23240 Chagrin Blvd, Beachwood OH (GC: Geis). GMP drawings dated 9-25-2026 permit set. Prepared 12/6/26 for the 12/7 bid, Rev 3. Internal estimating backup for the room-by-room head count. Head locations are approximate - this is a count, not a layout.',B),
 Paragraph(f'<b>REV 3 BASE: {T["base"]+F1W+F1D+TYP:,} heads</b> excluding stairs (Rod carries 18) - units {T["base"]:,} + floor 1 {F1W} wet + {F1D} dry canopy + floors 2-8 {TYP}. Maybes not in base: {T["M"]} balcony dry sidewalls, {F1Q} FCC pendents. Rev 2 was 1,757. Gap check: 0 gaps.',B),
 Spacer(1,6),
 Paragraph(f'ROD REVIEW: WHERE TO LOOK ({len(REV)} items)',H2),
 Paragraph('Everything below is also tagged on the sheets. Check the box when settled.',B),
 Table([['','Where','What to check']]+[['[ ]',w,Paragraph(t,B)] for w,t in REV],colWidths=[24,130,900],style=TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9)]),repeatRows=1),
 PageBreak(),Paragraph('Totals by head type',H2)]
totab=[['Area','Wet pendent (incl. F)','of which F (fixture)','Intermediate','Dry pendent','Base heads','Maybe dry SW','Maybe pendent','Rod'],
 ['Units (105)',T['P']+T['F'],T['F'],T['I'],0,T['base'],T['M'],0,'1,273'],
 ['Floor 1 commons',F1W,tot(S1,'F'),0,F1D,F1W+F1D,0,f'{F1Q} (FCC 106)','-'],
 [f'Floors 2-8 commons ({TYPN} x 7)',TYP,TYPF*7,0,0,TYP,0,0,'189'],
 ['Stairs','not counted','','','','','','','18 (use Rod)'],
 ['TOTAL (excl. stairs)',T['P']+T['F']+F1W+TYP,T['F']+tot(S1,'F')+TYPF*7,T['I'],F1D,T['base']+F1W+F1D+TYP,T['M'],F1Q,'']]
ts=TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,-1),(-1,-1),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9)])
story+=[Table(totab,style=ts),Spacer(1,6),
 Paragraph(f'REV 3 (12/6 late): fixture rule per Rod - surface-mounted lights are NOT obstructions; only pendants, fans and diffusers are. The RCP symbols were checked against the A-110 ceiling legend, the E-001 luminaire schedule and the E-30x unit tags: kitchen/bath/closet lights are A1 7 in. surface downlights, living/bedroom lights are B 12 in. surface downlights, and the 3 kitchen island lights per unit (none in 1A) are C pendants. Commons show surface downlights and strips only. F heads (added only to clear a pendant/diffuser): units {T["F"]} (Rev 2: 252). 6 ft minimum now checked per space (same room or open plan; a full-height wall clears it). Gap check on a 3 in. grid: 0 gaps in all 13 unit types and both commons sheets. Head positions placed by a coverage solver on traced room outlines, checked by eye - still approximate. Not a blind count on the units (Claude had seen Rod\'s numbers).',B),
 Paragraph('Unit multiplier table',H2),Table(rows,style=ts,repeatRows=1),
 Paragraph('Plan quality warnings',H2)]
for s in ['1E-ACC RCP (A-114A) has no room tags - rooms read off the floor plan.',
 '2C-ACC RCP (A-118A) is an untagged copy of 2C ("Copy 1") - accessible changes not shown; 2C count used.',
 'No separate RCPs for 2nd-floor variants (1A-2ND, 1E-2ND, etc.) - assumed same count as base type (21 units). Balconies on 2nd-floor variants assumed same.',
 '3A-ACC has no sheet - 3A count used.',
 'Typical floor RCP (A-603) has few room tags - common rooms identified from A-102; tag spots approximate.',
 'Floor 1: "all first floor work to be submitted under separate cover (future)" - tenant shells 140/150/160/170 not counted.']:
    story.append(Paragraph('&bull; '+s,B))
story.append(Paragraph('Code items to verify [VERIFY]',H2))
story.append(Paragraph('&bull; SURFACE LIGHTS (bid risk): Mack rule (Rod 12/6) - surface-mounted lights are not obstructions. Residential-sprinkler obstruction text found (IRC P2904.2.4.2.1 as adopted in S.C. Code Regs. 8-1246; older NFPA 13R 6.4.6.3.2) says a pendent within 3 ft of the center of a ceiling fan or surface mounted ceiling luminaire is obstructed. Confirm the NFPA 13 residential sprinkler text for the edition the AHJ enforces, and the head data sheet. If it holds, about 238 unit heads come back (Rev 2 count). Popcorn on the governing section number.',B))
story.append(Paragraph('&bull; PENDANTS, standard spray (commons): per an NFPA blog summary (2020-07-17), a fixture hanging more than 18 in. below the deflector obstructs only if over 4 ft wide. Not checked against code text. No pendants found in the commons, so no count effect. NFPA 13-2022 24.5 is the storage chapter - not this job.',B))
story.append(Paragraph('&bull; 6 ft minimum between heads in a space (Rod 12/6); some residential listings set a larger minimum - check the head data sheet.',B))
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
 'Kitchen island pendants (type C): hang height and final location - an F head in 1D and 3A rides on them.','ACT: no 2x2 grid ceilings found in the common areas on A-601/A-603, so no tile-centering applied. Rule kept for jobs that have ACT.']:
    story.append(Paragraph('&#9744; '+s,B))
story.append(Paragraph('Assumptions',H2))
for s in ['NFPA 13 throughout (Type IA, 8 stories + penthouse, high-rise). Existing garage dry systems remain.',
 'Drywall ceilings per RFI 19 (closed).','Spacing: units 16x16 (8 ft off wall) - 18x18 possible with a fire pump but not used; commons light hazard 14x14 (7 ft off wall).',
 'Laundry/mechanical closets in units = intermediate-temp pendent (I).','Borderline items carried as MAYBE per the 7-2 habit (not in base).']:
    story.append(Paragraph('&bull; '+s,B))
doc=SimpleDocTemplate(sys.argv[1],pagesize=landscape(TABLOID),leftMargin=36,rightMargin=36,topMargin=50,bottomMargin=40)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(T)
