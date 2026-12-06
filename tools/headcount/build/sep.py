import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys,json,math,itertools
import numpy as np
sys.path.insert(0,C4+'build')
from solver import inside, obst_dist
D=C4+''
def room_ok_positions(rects,fx,ppf,clear_ft,inset_ft,step_ft=0.25):
    step=step_ft*ppf
    xs=np.arange(min(r[0] for r in rects),max(r[2] for r in rects)+1,step)
    ys=np.arange(min(r[1] for r in rects),max(r[3] for r in rects)+1,step)
    X,Y=np.meshgrid(xs,ys); m=inside(X,Y,rects,inset=inset_ft*ppf)
    rf=[f for f in fx if inside(np.array([f[1]]),np.array([f[2]]),rects,inset=-6)[0]]
    if rf: m&=obst_dist(X,Y,rf)>=clear_ft*ppf
    return np.stack([X[m],Y[m]],1)
def samples(rects,ppf,s_ft=0.25):
    s=s_ft*ppf
    xs=np.unique(np.r_[np.arange(min(r[0] for r in rects),max(r[2] for r in rects)+1,s),[r[0] for r in rects],[r[2] for r in rects]])
    ys=np.unique(np.r_[np.arange(min(r[1] for r in rects),max(r[3] for r in rects)+1,s),[r[1] for r in rects],[r[3] for r in rects]])
    X,Y=np.meshgrid(xs,ys); m=inside(X,Y,rects); return np.stack([X[m],Y[m]],1)
def repair(pts,rooms,fx,ppf,half_of,clear_ft=2.75,inset_ft=1.0,minsep=6.0):
    pts=[list(p) for p in pts]
    act=[i for i,p in enumerate(pts) if p[2]!='M']
    def viol():
        out=[]
        for i,j in itertools.combinations(act,2):
            d=math.hypot(pts[i][0]-pts[j][0],pts[i][1]-pts[j][1])/ppf
            if d<minsep-1e-6: out.append((d,i,j))
        return sorted(out)
    cache={}
    for it in range(60):
        v=viol()
        if not v: break
        d,i,j=v[0]; moved=False
        for k in (i,j) if len(rooms[pts[i][3]][0] if False else rooms[pts[i][3]])>=0 else (i,j):
            room=pts[k][3]; rects=rooms[room]; half=half_of(room)
            if room not in cache: cache[room]=(room_ok_positions(rects,fx,ppf,clear_ft,inset_ft),samples(rects,ppf))
            cand,samp=cache[room]
            if len(cand)==0: continue
            mates=[m for m in act if m!=k and pts[m][3]==room]
            others=[m for m in act if m!=k]
            ok=np.ones(len(cand),bool)
            for m in others: ok&=np.hypot(cand[:,0]-pts[m][0],cand[:,1]-pts[m][1])>=minsep*ppf
            if not ok.any(): continue
            c=cand[ok]
            covm=np.zeros(len(samp),bool)
            for m in mates: covm|=(abs(samp[:,0]-pts[m][0])<=half)&(abs(samp[:,1]-pts[m][1])<=half)
            need=samp[~covm]
            if len(need):
                full=((abs(c[:,None,0]-need[None,:,0])<=half)&(abs(c[:,None,1]-need[None,:,1])<=half)).all(1)
                c=c[full]
            if len(c)==0: continue
            b=c[np.argmin(np.hypot(c[:,0]-pts[k][0],c[:,1]-pts[k][1]))]
            pts[k][0],pts[k][1]=int(b[0]),int(b[1]); moved=True; break
        if not moved:
            act_pair=(i,j); break
    left=[(round(d,1),pts[i][3],pts[j][3]) for d,i,j in viol()]
    return [tuple(p) for p in pts],left
