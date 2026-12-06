import pdfplumber, json, sys
def fixtures(pdf, box, cmin=10, cmax=40):
    x0,y0,x1,y1=box
    out=[]
    with pdfplumber.open(pdf) as p:
        pg=p.pages[0]
        for cv in pg.curves:
            x=(cv['x0']+1296)*2; y=(cv['top']-864)*2; w=cv['width']*2; h=cv['height']*2
            cx,cy=x+w/2,y+h/2
            if x0<cx<x1 and y0<cy<y1 and abs(w-h)<3 and cmin<=w<=cmax:
                out.append(('C',round(cx),round(cy),round(w)))
        for r in pg.rects:
            x=(r['x0']+1296)*2; y=(r['top']-864)*2; w=r['width']*2; h=r['height']*2
            cx,cy=x+w/2,y+h/2
            L,S=max(w,h),min(w,h)
            if x0<cx<x1 and y0<cy<y1 and 4<=S<=30 and (130<=L<=300) :
                out.append(('S',round(cx),round(cy),round(L),round(w),round(h)))
    # dedupe
    ded=[]
    for f in out:
        if not any(abs(f[1]-g[1])<8 and abs(f[2]-g[2])<8 and f[0]==g[0] for g in ded): ded.append(f)
    return ded
if __name__=='__main__':
    print(json.dumps(fixtures(sys.argv[1], json.loads(sys.argv[2]))))

def diffusers(pdf, box):
    """Grey X-box symbols: two crossing diagonal lines of similar length."""
    x0,y0,x1,y1=box
    diags=[]
    with pdfplumber.open(pdf) as p:
        pg=p.pages[0]
        for l in pg.lines+pg.curves:
            pts=l.get('pts') or []
            if len(pts)!=2: continue
            (ax,ay),(bx,by)=pts
            ax,bx=(ax+1296)*2,(bx+1296)*2
            ay,by=(ay-864)*2,(by-864)*2
            dx,dy=abs(ax-bx),abs(ay-by)
            if 12<dx<120 and 12<dy<120 and 0.33<dx/dy<3:
                cx,cy=(ax+bx)/2,(ay+by)/2
                if x0<cx<x1 and y0<cy<y1: diags.append((cx,cy,dx,dy,(ax-bx)*(ay-by)>0))
    out=[]
    for a in diags:
        for b in diags:
            if a[4] and not b[4] and abs(a[0]-b[0])<4 and abs(a[1]-b[1])<4 and abs(a[2]-b[2])<4:
                if not any(abs(a[0]-o[1])<10 and abs(a[1]-o[2])<10 for o in out):
                    out.append(('D',round(a[0]),round(a[1]),round(max(a[2],a[3])),round(a[2]),round(a[3])))
    return out
