import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys,json,math,itertools
sys.path.insert(0,C4+'build')
from solver import solve
def pairs(pts,ppf,minsep=6.0):
    a=[i for i,p in enumerate(pts) if p[2]!='M']; out=[]
    for i,j in itertools.combinations(a,2):
        d=math.hypot(pts[i][0]-pts[j][0],pts[i][1]-pts[j][1])/ppf
        if d<minsep: out.append((d,i,j))
    return sorted(out)
def fix(pts,rooms,fx,kw_of,ppf):
    pts=[list(p) for p in pts]; failed=set()
    for it in range(80):
        v=[x for x in pairs(pts,ppf) if (pts[x[1]][3],pts[x[2]][3]) not in failed]
        if not v: break
        d,i,j=v[0]; done=False
        for k in (j,i):
            room=pts[k][3]
            others=[(p[0],p[1]) for p in pts if p[3]!=room and p[2]!='M']
            types=[p[2] for p in pts if p[3]==room]
            kw=kw_of(room)
            a=solve(rooms[room],fx,excl=others,**kw)
            if any(isinstance(x,str) for x in a): continue
            base='I' if 'I' in types else ('D' if 'D' in types else ('Q' if 'Q' in types else 'P'))
            nprev=len(types)
            keep=[p for p in pts if p[3]!=room]
            new=[[int(x),int(y),(base if n<max(1,nprev-types.count('F')) else 'F'),room] for n,(x,y) in enumerate(a)]
            pts=keep+new; done=True; break
        if not done: failed.add((pts[i][3],pts[j][3]))
    left=[(round(d,1),pts[i][3],pts[j][3]) for d,i,j in pairs(pts,ppf)]
    return [tuple(p) for p in pts],left
