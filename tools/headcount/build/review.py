import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys, json, math
sys.path.insert(0,C4+'build')
from fixtures import fixtures
from PIL import Image, ImageDraw
D=C4+''
CL=108  # 3 ft @ 36 px/ft
def segdist(px,py,f):
    if f[0]=='C': return math.hypot(px-f[1],py-f[2])
    _,cx,cy,L,w,h=f
    hx,hy=w/2,h/2
    dx=max(abs(px-cx)-hx,0); dy=max(abs(py-cy)-hy,0); return math.hypot(dx,dy)
def mind(px,py,fx): return min([segdist(px,py,f) for f in fx]+[9999])
def load_fx(u,sheet,box):
    fx=fixtures(D+'src/'+sheet+'.pdf',box)
    return fx
def render(u,sheet,box,pts,fx,out,scale=0.75,half=288):
    im=Image.open(D+'png/U_'+sheet+'-1.png').convert('RGB')
    ov=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(ov)
    for i,(x,y,t) in enumerate(pts):
        if t in 'PIF':
            d.rectangle((x-half,y-half,x+half,y+half),fill=(0,200,0,28),outline=(0,160,0,160),width=2)
    for f in fx:
        if f[0]=='C': d.ellipse((f[1]-CL,f[2]-CL,f[1]+CL,f[2]+CL),outline=(0,150,255,255),width=3)
        else: d.rectangle((f[1]-f[4]/2-CL,f[2]-f[5]/2-CL,f[1]+f[4]/2+CL,f[2]+f[5]/2+CL),outline=(0,150,255,255),width=3)
    for i,(x,y,t) in enumerate(pts):
        col=(220,0,0,255) if t in 'PI' else (255,120,0,255) if t=='F' else (200,0,200,255)
        d.ellipse((x-12,y-12,x+12,y+12),outline=col,width=5)
        d.text((x+14,y-6),f'{i}{t}',fill=col)
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB').crop(box)
    im=im.resize((int(im.width*scale),int(im.height*scale)))
    im.save(out)
