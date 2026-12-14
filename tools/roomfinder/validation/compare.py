"""Room finder rooms vs the hand traces behind the Rev 3 bid record: IoU per room.
Usage: python3 tools/roomfinder/validation/compare.py OUT_DIR   (OUT_DIR from run_all.sh). Read only."""
import os, sys, json
import numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools', 'headcount', 'build'))
from rooms import full
O = sys.argv[1]
SHEETS = {'1A':'A-110_1A','1B':'A-111_1B','1C':'A-112_1C','1D':'A-113_1D','1E':'A-114_1E','1E-ACC':'A-114A_1E-ACC',
          '1F':'A-115_1F','2A':'A-116_2A','2B':'A-117_2B','2C':'A-118_2C','2C-ACC':'A-118A_2C-ACC','2D':'A-119_2D','3A':'A-120_3A'}
D = 4
def mask(rects):
    m = np.zeros((3456 // D + 1, 5184 // D + 1), bool)
    for a, b, c, d in rects:
        m[int(b) // D:int(d) // D, int(a) // D:int(c) // D] = True
    return m
tot = []
for u, st in SHEETS.items():
    try:
        j = json.load(open(os.path.join(O, st + '_rooms.json')))
    except FileNotFoundError:
        print(u, 'NO OUTPUT'); continue
    auto = [(r['name'], mask(r['rects']), r['area_sf']) for v in j['views'] for r in v['rooms']]
    ppf = j['views'][0]['px_per_ft_144dpi']
    print(f"== {u} ({st}) hand {len(full(u))} rooms, auto {len(auto)}")
    used = set()
    for k, rs in full(u).items():
        hm = mask(rs)
        iou, i = max(((int((hm & am).sum()) / max(int((hm | am).sum()), 1), i) for i, (_, am, _) in enumerate(auto)), default=(0, -1))
        used.add(i)
        hsf = hm.sum() * D * D / ppf ** 2
        nm = auto[i][0] if i >= 0 else '-'
        tot.append(iou)
        print(f"  {k:22s} {hsf:6.0f} sf  IoU {iou:.2f}  <- {nm[:40]} ({auto[i][2] if i >= 0 else 0} sf)")
    for i, (nm, am, sf) in enumerate(auto):
        if i not in used:
            print(f"  (extra) {nm[:40]} {sf} sf")
t = np.array(tot)
print(f"\nrooms {len(t)}  IoU>=0.9: {(t>=.9).sum()}  0.75-0.9: {((t>=.75)&(t<.9)).sum()}  <0.75: {(t<.75).sum()}  median {np.median(t):.2f}")
