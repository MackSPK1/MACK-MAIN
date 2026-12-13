import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys,json; sys.path.insert(0,C4+'build')
from rooms import full
from solver import solve
from fxclass import obstructions
from heads import U
D=C4+''
cr=json.load(open(D+'crops.json'))
res={}
only=sys.argv[1:] 
from need import need
need([D+p for u,d in U.items() if not only or u in only for p in ('src/'+d['sheet']+'.pdf','png/U_'+d['sheet']+'-1.png')],'Rev 3 solve')
for u,d in U.items():
    if only and u not in only: continue
    box=cr[u]; src=D+'src/'+d['sheet']+'.pdf'
    # Rev 3: obstructions only (island pendants + diffusers); surface downlights A1/B dropped (Checklist s.13, Rod Dec 6 late)
    fx,_cl=obstructions(src,D+'png/U_'+d['sheet']+'-1.png',box)
    pts=[]; notes=[]
    for room,rects in full(u).items():
        a=solve(rects,fx); b=solve(rects,[])
        flags=[x for x in a if isinstance(x,str)]; a=[x for x in a if not isinstance(x,str)]
        nb=len([x for x in b if not isinstance(x,str)])
        if 'NOCLEAR' in flags or 'UNCOVERED' in flags:
            a=[x for x in b if not isinstance(x,str)]; flags=['NOCLEAR']
        t='I' if 'Laundry' in room else 'P'
        for i,(x,y) in enumerate(a):
            pts.append((int(x),int(y),'F' if i>=nb else t,room))
        if flags: notes.append(f'{room}: {flags}')
        if len(a)!=nb or flags: print(u,room,len(a),'vs nofix',nb,flags)
    pts+= [(x,y,t,'Balcony') for x,y,t in d['pts'] if t=='M']
    res[u]=dict(pts=pts,notes=notes,fx=fx)
    n=sum(1 for p in pts if p[2] in 'PIF'); nf=sum(1 for p in pts if p[2]=='F')
    print('==',u,'base',n,'F',nf,'M',sum(1 for p in pts if p[2]=='M'))
json.dump(res,open(D+'fx/solved.json','w'))
