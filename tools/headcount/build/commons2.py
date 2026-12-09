import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys,json; sys.path.insert(0,C4+'build')
import pdfplumber
from solver import solve
from fixtures import diffusers
D=C4+''
def cfx(pdf,box):
    x0,y0,x1,y1=box; out=[]
    with pdfplumber.open(pdf) as p:
        pg=p.pages[0]
        for r in pg.curves+pg.rects:
            x=(r['x0']+1296)*2; y=(r['top']-864)*2; w=r['width']*2; h=r['height']*2; cx,cy=x+w/2,y+h/2
            if not(x0<cx<x1 and y0<cy<y1): continue
            if abs(w-h)<2 and 6<=w<=12: out.append(['C',round(cx),round(cy),round(w)])
            elif 3<min(w,h)<14 and 50<max(w,h)<170: out.append(['S',round(cx),round(cy),round(max(w,h)),round(w),round(h)])
    ded=[]
    for f in out+[list(d) for d in diffusers(pdf,box)]:
        if not any(abs(f[1]-g[1])<5 and abs(f[2]-g[2])<5 for g in ded): ded.append(f)
    return ded
# rooms: name -> (rects, hazard, head type)  hazard LH=14x14 half 7, OH half 5.7 ; type P pendent wet, D dry pendent
F1={
 'Vestibule 111 (W)':([(613,1823,740,2070)],'LH','P'),
 'Corridor 112/113':([(740,1943,2239,2037)],'LH','P'),
 'Comm 123':([(1680,1823,1747,1937)],'LH','P'),
 "Women's RR 114":([(1870,2037,2240,2330)],'LH','P'),
 'Fire Command Ctr 106':([(1915,2350,2400,2555)],'LH','Q'),
 'N Vestibule 110':([(2378,1222,2606,1358)],'LH','P'),
 'N Lobby 109':([(2239,1358,2750,1578),(2239,1578,2583,1939),(2239,1939,2583,2037)],'LH','P'),
 'Amenities 130':([(2750,1167,3237,1578),(2583,1578,3237,1939)],'LH','P'),
 'Comm 122':([(3239,1811,3311,1900)],'LH','P'),
 'Corridor 120':([(2583,1943,4157,2037)],'LH','P'),
 'E Vestibule':([(4243,1830,4377,2070),(4157,1943,4243,2037)],'LH','P'),
 'Elev Lobby 100':([(2403,2037,2583,2511)],'LH','P'),
 'Mail 104':([(2583,2353,3061,2478)],'LH','P'),
 'S Lobby 101 + Concierge 103':([(2244,2511,2750,2772)],'LH','P'),
 'S Vestibule 102':([(2381,2778,2606,2911)],'LH','P'),
 'Packages 105 (OH?)':([(3061,2183,3233,2506)],'OH','P'),
 'Elec 116':([(2750,2037,2848,2167)],'LH','P'),
 "Men's RR 119":([(2850,2067,2978,2344)],'LH','P'),
 'Corridor 117':([(2978,2037,3056,2178)],'LH','P'),
 'Janitor 118':([(2978,2222,3056,2344)],'LH','P'),
 'Unisex 115':([(3056,2037,3178,2178)],'LH','P'),
 'N Canopy (overhang >4 ft)':([(2261,1111,2728,1222),(2261,1222,2378,1256),(2606,1222,2728,1256)],'LH','D'),
 'S Canopy (overhang >4 ft)':([(2261,2911,2728,3022),(2261,2875,2381,2911),(2606,2875,2728,2911)],'LH','D'),  # Rev 3.1 (Dec 8): was traced ~5.5 ft west and ~2.5 ft short; now mirrors N canopy to the slatted soffit
}
TYP={
 'Corridor 320':([(1080,1945,3660,2022),(3660,1810,3860,2022),(3760,2022,3860,2085),(1220,1810,1320,1945)],'LH','P'),
 'Storage 224':([(1320,1810,1395,1940)],'LH','P'),
 'Comm 223':([(1755,1790,1895,1940)],'LH','P'),
 'Trash 225 (OH?)':([(1995,2035,2085,2200)],'OH','P'),
 'Elec/Mech 226':([(2085,2035,2210,2210)],'LH','P'),
 'Elev Lobby 300':([(2400,2022,2580,2350)],'LH','P'),
 'Room 216':([(2735,2035,2850,2165)],'LH','P'),
 'Room by 216/215':([(2850,2035,2980,2160)],'LH','P'),
 'Corridor 217':([(2980,2030,3050,2330)],'LH','P'),
 'Trash 219 (OH?)':([(3180,2030,3290,2330)],'OH','P'),
 'Storage 221':([(3595,1810,3660,1940)],'LH','P'),
}
def run(sheet,rooms,box):
    fx=cfx(D+'src/'+sheet+'.pdf',box)
    # Rev 3 (Checklist s.13, Rod Dec 6 late): only pendants, fans and diffusers obstruct. A-601/A-603 show
    # surface downlights and 4/8 ft strips only (no pendants or fans), so diffusers ('D') are all that's kept.
    fx=[f for f in fx if f[0]=='D']
    res=[]; summary=[]
    for name,(rects,haz,t) in rooms.items():
        half=7 if haz=='LH' else 5.7
        a=solve(rects,fx,ppf=18,half_ft=half,clear_ft=2.75,minsep_ft=6,step_ft=0.5,inset_ft=0.75)
        b=solve(rects,[],ppf=18,half_ft=half,clear_ft=2.75,minsep_ft=6,step_ft=0.5,inset_ft=0.75)
        flags=[x for x in a if isinstance(x,str)]; a=[x for x in a if not isinstance(x,str)]
        nb=len([x for x in b if not isinstance(x,str)])
        if 'NOCLEAR' in flags or 'UNCOVERED' in flags: a=[x for x in b if not isinstance(x,str)]; flags=['NOCLEAR']
        for i,(x,y) in enumerate(a): res.append([int(x),int(y),('F' if (i>=nb and t=='P') else t),name])
        summary.append([name,haz,t,len(a),nb,flags])
        print(sheet,name,haz,t,len(a),'nofix',nb,flags)
    return dict(pts=res,summary=summary,fx=fx)
if __name__=='__main__':
  from need import need; need([D+'src/A-601.pdf',D+'src/A-603.pdf'],'commons solve')
  out={'A-601':run('A-601',F1,(500,1050,4500,3050)),'A-603':run('A-603',TYP,(1050,1750,3900,2400))}
  json.dump(out,open(D+'fx/commons_solved.json','w'))
