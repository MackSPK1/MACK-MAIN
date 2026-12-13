"""Rev 4 re-solve: Dec 7 fixture rule (fxrule.py). Writes fx/solved_rev4.json; Rev 3 fx/solved.json is left alone.
python3 build/solve_rev4.py [units...]   (needs src/<sheet>.pdf and png/U_<sheet>-1.png)"""
import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys,json; sys.path.insert(0,C4+'build')
from rooms import full
from solver import solve
from fxclass import classify
from fixtures import fixtures, diffusers
from fxrule import rule_fx
from heads import U
from sep3 import pairs, doorway
cr=json.load(open(C4+'crops.json')); R3=json.load(open(C4+'fx/solved.json'))
only=sys.argv[1:]
from need import need
bad=[u for u in only if u not in U]
if bad: sys.exit(f'STOP: unknown unit(s) {bad}. Known: {list(U)}')
need([C4+p for u,d in U.items() if not only or u in only for p in ('src/'+d['sheet']+'.pdf','png/U_'+d['sheet']+'-1.png')],'Rev 4 solve')
HALF=float(os.environ.get('HALF','8'))  # what-if: listed coverage half-spacing in ft (8 = 16x16)
OUT=os.environ.get('OUT','fx/solved_rev4.json')
# Closet rule (Rod, Dec 13, 2026): a closet of 400 cu ft or less gets a single head at the highest ceiling level
# without regard to obstructions (Rod: NFPA language; section not yet confirmed in LiNK, see Code Calls L12).
# Volume = traced floor area x CEIL_FT (9'-0" GYP-1 per RFI 19 on Commerce IV). Replaces the 12 sf rule from earlier Dec 13.
# Bigger closets with no spot clear of the light stay a Rod call.
import re; from shapely.geometry import box as _box; from shapely.ops import unary_union
SMALL=re.compile(r'clos|wic|coat|linen|vest',re.I); CLOSET_CF=400; CEIL_FT=float(os.environ.get('CEIL_FT','9'))
def sqft(rects,ppf=36): return unary_union([_box(*q) for q in rects]).area/ppf/ppf
out=json.load(open(os.path.join(C4,OUT))) if os.path.exists(os.path.join(C4,OUT)) else {}
for u,d in U.items():
    if only and u not in only: continue
    src=C4+'src/'+d['sheet']+'.pdf'
    box=cr[u]; cl=classify(src,C4+'png/U_'+d['sheet']+'-1.png',box)
    strips=[f for f in fixtures(src,box) if f[0]=='S']
    fx=rule_fx(cl,strips,diffusers(src,box))
    pts=[]; notes=[]; closet=set()
    for room,rects in full(u).items():
        cf=sqft(rects)*CEIL_FT
        if SMALL.search(room) and cf<=CLOSET_CF:   # closet rule: 1 head, obstructions ignored
            b=solve(rects,fx,clear_ft=0,half_ft=HALF)   # a spot clear of the light if one head can do it
            ign=len(b)!=1 or isinstance(b[0],str)
            if ign: b=[x for x in solve(rects,[],half_ft=HALF) if not isinstance(x,str)][:1]
            closet.add(room)
            pts+=[(int(x),int(y),'I' if 'Laundry' in room else 'P',room) for x,y in b]
            if ign: notes.append(f'{room}: closet rule ({cf:.0f} cu ft) - 1 head, no spot clears the light, obstruction ignored')
            r3=sum(1 for p in R3[u]['pts'] if p[3]==room and p[2] in 'PIF')
            if r3!=1: print(u,room,'closet rule 1 head, rev3',r3)
            continue
        a=solve(rects,fx,clear_ft=0,half_ft=HALF); b=solve(rects,[],half_ft=HALF)
        flags=[x for x in a if isinstance(x,str)]; a=[x for x in a if not isinstance(x,str)]
        nb=len([x for x in b if not isinstance(x,str)])
        if flags:   # no clear spot at all: keep the plain layout
            a=[x for x in b if not isinstance(x,str)]
            notes.append(f'{room}: no spot clears the fixtures - Rod call')
        t='I' if 'Laundry' in room else 'P'
        for i,(x,y) in enumerate(a): pts.append((int(x),int(y),'F' if i>=nb else t,room))
        r3=sum(1 for p in R3[u]['pts'] if p[3]==room and p[2] in 'PIF')
        if len(a)!=r3 or flags: print(u,room,'rev4',len(a),'rev3',r3,'no-fixture min',nb,flags)
    # 6 ft repair (sep3 rule: same space, no wall, doors count as walls): re-solve one room of each
    # offending pair with the other room's heads held 6 ft away. Tries the room with fewer heads first.
    png=C4+'png/U_'+d['sheet']+'-1.png'; rooms=full(u)
    for it in range(20):
        bad=[b for b in pairs(pts,36,png)[0] if not doorway(u,pts[b[1]][3],pts[b[2]][3])]
        if not bad: break
        _,i,j,_w=bad[0]; done=False
        for k,o in sorted(((i,j),(j,i)),key=lambda t:sum(p[3]==pts[t[0]][3] for p in pts)):
            room=pts[k][3]; ex=[(p[0],p[1]) for p in pts if p[3]==pts[o][3]]
            a=solve(rooms[room],[] if room in closet else fx,clear_ft=0,half_ft=HALF,excl=ex)
            if any(isinstance(x,str) for x in a): a=solve(rooms[room],[],half_ft=HALF,excl=ex)
            if any(isinstance(x,str) for x in a): continue
            t='I' if 'Laundry' in room else 'P'; nb=len([x for x in solve(rooms[room],[],half_ft=HALF) if not isinstance(x,str)])
            if room in closet: a=a[:1]
            pts=[p for p in pts if p[3]!=room]+[(int(x),int(y),'F' if n>=nb else t,room) for n,(x,y) in enumerate(a)]
            print(u,'6 ft repair:',room,'re-solved,',len(a),'heads'); done=True; break
        if not done: notes.append(f'{pts[i][3]} / {pts[j][3]}: under 6 ft, no wall found, repair failed - Rod call'); break
    pts+=[tuple(p) for p in R3[u]['pts'] if p[2]=='M']
    out[u]=dict(pts=pts,notes=notes,fx=fx)
    n=sum(1 for p in pts if p[2] in 'PIF'); n3=sum(1 for p in R3[u]['pts'] if p[2] in 'PIF')
    print('==',u,'rev4',n,'rev3',n3,'F',sum(1 for p in pts if p[2]=='F'))
json.dump(out,open(os.path.join(C4,OUT),'w'))
