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
# Small closet rule (Rod, Dec 13, 2026; house rule, code basis not checked): a closet of 12 sq ft or less
# with no spot clear of its light still gets 1 head, no F head added. The assumption is everything in a space
# that small gets wet. Anything bigger with no clear spot stays a Rod call.
import re; from shapely.geometry import box as _box; from shapely.ops import unary_union
SMALL=re.compile(r'clos|wic|coat|linen|vest',re.I); SMALL_SF=12
def sqft(rects,ppf=36): return unary_union([_box(*q) for q in rects]).area/ppf/ppf
out=json.load(open(os.path.join(C4,OUT))) if os.path.exists(os.path.join(C4,OUT)) else {}
for u,d in U.items():
    if only and u not in only: continue
    src=C4+'src/'+d['sheet']+'.pdf'
    box=cr[u]; cl=classify(src,C4+'png/U_'+d['sheet']+'-1.png',box)
    strips=[f for f in fixtures(src,box) if f[0]=='S']
    fx=rule_fx(cl,strips,diffusers(src,box))
    pts=[]; notes=[]
    for room,rects in full(u).items():
        a=solve(rects,fx,clear_ft=0,half_ft=HALF); b=solve(rects,[],half_ft=HALF)
        flags=[x for x in a if isinstance(x,str)]; a=[x for x in a if not isinstance(x,str)]
        nb=len([x for x in b if not isinstance(x,str)])
        if flags:   # no clear spot at all: keep the plain layout
            a=[x for x in b if not isinstance(x,str)]
            if nb==1 and SMALL.search(room) and sqft(rects)<=SMALL_SF:   # small closet rule (Rod 12/13/26)
                notes.append(f'{room}: small closet rule ({sqft(rects):.0f} sf) - 1 head, no spot clears the light (house rule 12/13/26)')
            else: notes.append(f'{room}: no spot clears the fixtures - Rod call')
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
            a=solve(rooms[room],fx,clear_ft=0,half_ft=HALF,excl=ex)
            if any(isinstance(x,str) for x in a): a=solve(rooms[room],[],half_ft=HALF,excl=ex)
            if any(isinstance(x,str) for x in a): continue
            t='I' if 'Laundry' in room else 'P'; nb=len([x for x in solve(rooms[room],[],half_ft=HALF) if not isinstance(x,str)])
            pts=[p for p in pts if p[3]!=room]+[(int(x),int(y),'F' if n>=nb else t,room) for n,(x,y) in enumerate(a)]
            print(u,'6 ft repair:',room,'re-solved,',len(a),'heads'); done=True; break
        if not done: notes.append(f'{pts[i][3]} / {pts[j][3]}: under 6 ft, no wall found, repair failed - Rod call'); break
    pts+=[tuple(p) for p in R3[u]['pts'] if p[2]=='M']
    out[u]=dict(pts=pts,notes=notes,fx=fx)
    n=sum(1 for p in pts if p[2] in 'PIF'); n3=sum(1 for p in R3[u]['pts'] if p[2] in 'PIF')
    print('==',u,'rev4',n,'rev3',n3,'F',sum(1 for p in pts if p[2]=='F'))
json.dump(out,open(os.path.join(C4,OUT),'w'))
