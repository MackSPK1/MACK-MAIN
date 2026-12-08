"""Rev 4 obstruction rule (Rod, Dec 7 2026; NFPA 13 (2025) 12.1.10.2.1.3, Checklist s.13).
Residential pendents clear every ceiling fixture, surface-mounted included, by
4 x the fixture's widest dimension, 36 in. max, measured to the fixture's nearest edge.
Flush recessed cans need no clearance (none on the Commerce IV RCPs). Ceiling fans per
12.1.10.2.1.9 (none on Commerce IV). Diffusers keep the Rev 3 treatment (2.75 ft to edge).
Sizes are real sizes (E-001 / RCP legend), not symbol sizes:
  DL   A1 7 in. surface downlight      -> 28 in.
  DL36 B 12 in. surface downlight      -> 36 in.
  PEND decorative / island pendant     -> 36 in. (size not on E-001 as read; [VERIFY] - max assumed)
  S    4 ft / 8 ft surface strip        -> 36 in.
Returns solver fixtures ['E', cx, cy, w, h, clear_px]; call solve(..., clear_ft=0)."""
def rule_fx(cl, strips=(), diffs=(), ppf=36):
    inch=ppf/12.0; out=[]
    for k,x,y,w in cl:
        if k=='DL':   d,c=7,28
        elif k=='DL36': d,c=12,36
        elif k in ('PEND','FAN'): d,c=w/inch,36
        else: continue
        out.append(['E',x,y,d*inch,d*inch,c*inch])
    for s in strips:   # ('S',cx,cy,L,w,h)
        out.append(['E',s[1],s[2],s[4],s[5],36*inch])
    for dd in diffs:   # ('D',cx,cy,max,w,h): 2.75 ft to edge, as Rev 3
        out.append(['E',dd[1],dd[2],dd[4],dd[5],2.75*ppf])
    return out
