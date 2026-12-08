import numpy as np, math, itertools, random
def obst_dist(X,Y,fx):
    d=np.full(X.shape,1e9)
    for f in fx:
        if f[0]=='C': dd=np.hypot(X-f[1],Y-f[2])-0  # to center (fixture center rule)
        elif f[0]=='E':  # Rev 4 (Dec 7 rule): ['E',cx,cy,w,h,clear_px]; distance to nearest edge minus that fixture's clearance
            w,h=f[3],f[4]; dd=np.hypot(np.maximum(abs(X-f[1])-w/2,0),np.maximum(abs(Y-f[2])-h/2,0))-f[5]
        else:
            w,h=f[4],f[5]; dd=np.hypot(np.maximum(abs(X-f[1])-w/2,0),np.maximum(abs(Y-f[2])-h/2,0))
        d=np.minimum(d,dd)
    return d
def inside(X,Y,rects,inset=0):
    m=np.zeros(X.shape,bool)
    for (a,b,c,e) in rects: m|=(X>=a+inset)&(X<=c-inset)&(Y>=b+inset)&(Y<=e-inset)
    return m
def solve(rects, fx, ppf=36, half_ft=8, clear_ft=2.75, minsep_ft=6, step_ft=0.5, maxn=4, inset_ft=1.0, samp_ft=0.25, excl=(), excl_ft=6.0):
    half=half_ft*ppf; clear=clear_ft*ppf; step=step_ft*ppf; sstep=samp_ft*ppf
    xs=np.unique(np.r_[np.arange(min(r[0] for r in rects),max(r[2] for r in rects)+1,step),[r[0] for r in rects],[r[2] for r in rects]])
    ys=np.unique(np.r_[np.arange(min(r[1] for r in rects),max(r[3] for r in rects)+1,step),[r[1] for r in rects],[r[3] for r in rects]])
    X,Y=np.meshgrid(xs,ys)
    sx=np.unique(np.r_[np.arange(min(r[0] for r in rects),max(r[2] for r in rects)+1,sstep),[r[0] for r in rects],[r[2] for r in rects]])
    sy=np.unique(np.r_[np.arange(min(r[1] for r in rects),max(r[3] for r in rects)+1,sstep),[r[1] for r in rects],[r[3] for r in rects]])
    SX,SY=np.meshgrid(sx,sy); sm=inside(SX,SY,rects); samp=np.stack([SX[sm],SY[sm]],1)
    fx=[f for f in fx if inside(np.array([f[1]]),np.array([f[2]]),rects,inset=-6)[0]]
    cm=inside(X,Y,rects,inset=inset_ft*ppf)
    for (ex,ey) in excl: cm&=np.hypot(X-ex,Y-ey)>=excl_ft*ppf
    if excl and not cm.any(): return ['UNCOVERED']
    if fx:
        od=obst_dist(X,Y,fx); ok=cm&(od>=clear)
        if not ok.any():
            k=np.argmax(np.where(cm,od,-1)); return [(X.flat[k],Y.flat[k]),'NOCLEAR']
        cm=ok
    cand=np.stack([X[cm],Y[cm]],1)
    cov=(abs(cand[:,None,0]-samp[None,:,0])<=half)&(abs(cand[:,None,1]-samp[None,:,1])<=half)
    def score(idx):
        H=cand[list(idx)]
        dmax=np.max(np.min(np.maximum(abs(samp[:,None,0]-H[None,:,0]),abs(samp[:,None,1]-H[None,:,1])),1))
        return dmax
    N=len(cand)
    full=cov.all(1)
    if full.any():
        idx=np.where(full)[0]; best=min(idx,key=lambda i:score([i])); return [tuple(cand[best])]
    # 2 heads
    if N>1500:
        sel=np.random.RandomState(0).choice(N,1500,replace=False)
    else: sel=np.arange(N)
    best=None;bs=1e9
    C=np.packbits(cov[sel],axis=1); FULL=np.packbits(np.ones(cov.shape[1],bool))
    for ii in range(len(sel)):
        ok=((C[ii][None,:]|C)==FULL[None,:]).all(1)
        js=np.where(ok)[0]
        for j in js:
            a,b=sel[ii],sel[j]
            if np.hypot(*(cand[a]-cand[b]))<minsep_ft*ppf: continue
            s=score([a,b])
            if s<bs: bs=s;best=(a,b)
    if best: return [tuple(cand[i]) for i in best]
    # greedy for 3+, then drop redundant heads
    best=None
    for seed in range(40):
        rs=np.random.RandomState(seed)
        chosen=[]; covered=np.zeros(len(samp),bool)
        for k in range(80):
            gain=(cov&~covered[None,:]).sum(1).astype(float)
            for c in chosen: gain[np.hypot(*(cand-cand[c]).T)<minsep_ft*ppf]=-1
            if seed: gain=gain+rs.rand(len(gain))*gain.max()*0.15
            i=int(np.argmax(gain))
            if gain[i]<=0: break
            chosen.append(i); covered|=cov[i]
            if covered.all(): break
        if not covered.all(): continue
        for c in list(chosen):
            rest=[x for x in chosen if x!=c]
            if rest and cov[rest].any(0).all(): chosen=rest
        if best is None or len(chosen)<len(best): best=chosen
    # regular-grid layout per rectangle, snapped to nearest clear candidate, then pruned
    g=[]
    for (x0,y0,x1,y1) in rects:
        nx=max(1,int(np.ceil((x1-x0)/(2*half)-1e-9))); ny=max(1,int(np.ceil((y1-y0)/(2*half)-1e-9)))
        for i in range(nx):
            for j in range(ny):
                px=x0+(i+0.5)*(x1-x0)/nx; py=y0+(j+0.5)*(y1-y0)/ny
                k=int(np.argmin(np.hypot(cand[:,0]-px,cand[:,1]-py)))
                if k not in g: g.append(k)
    if cov[g].any(0).all():
        for c_ in list(g):
            rest=[x for x in g if x!=c_]
            if rest and cov[rest].any(0).all(): g=rest
        if best is None or len(g)<len(best): best=g
    if best is None: return ['UNCOVERED']
    return [tuple(cand[i]) for i in best]
