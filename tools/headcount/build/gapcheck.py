"""Gap check, numbers only: every room sampled on a grid (half-spacing/32: 3 in. in units, about 2.6 in. in commons)
against its own heads' coverage squares. Must be 0 gaps on every takeoff (Checklist s.13)."""
import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys,json,numpy as np; sys.path.insert(0,C4+'build')
def gaps(rooms,pts,half_of):
    out={}
    for name,rects in rooms.items():
        hs=np.array([(p[0],p[1]) for p in pts if p[3]==name and p[2] in 'PIFDQ'],float).reshape(-1,2)
        half=half_of(name); step=half/32; g=0
        for r in rects:
            xs=np.arange(r[0]+step/2,r[2],step); ys=np.arange(r[1]+step/2,r[3],step)
            X,Y=np.meshgrid(xs,ys); P=np.stack([X.ravel(),Y.ravel()],1)
            if len(hs)==0: g+=len(P); continue
            c=((abs(P[:,None,0]-hs[None,:,0])<=half)&(abs(P[:,None,1]-hs[None,:,1])<=half)).any(1)
            g+=int((~c).sum())
        if g: out[name]=g
    return out
if __name__=='__main__':
    from rooms import full; from heads import U
    S=json.load(open(C4+'fx/solved.json')); tot=0
    for u in U:
        r=gaps(full(u),S[u]['pts'],lambda n:288); tot+=sum(r.values()); print(u,r or 'NONE')
    if os.path.exists(C4+'fx/commons_solved.json'):
        from commons2 import F1,TYP
        C=json.load(open(C4+'fx/commons_solved.json'))
        for s,R in (('A-601',F1),('A-603',TYP)):
            r=gaps({k:v[0] for k,v in R.items()},C[s]['pts'],lambda n:(5.7 if R[n][1]=='OH' else 7)*18); tot+=sum(r.values()); print(s,r or 'NONE')
    print('TOTAL GAPS',tot)
