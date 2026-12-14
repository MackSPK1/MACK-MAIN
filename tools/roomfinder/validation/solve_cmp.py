"""Rev 3 solver on room-finder rooms vs the hand-traced rooms (the bid record, fx/solved.json).
Works on a temp copy of tools/headcount so nothing in the repo's fx/ can be written.
Usage: python3 tools/roomfinder/validation/solve_cmp.py OUT_DIR [unit ...]"""
import os, sys, json, shutil, tempfile
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
C4 = os.path.join(tempfile.mkdtemp(prefix='c4run_'), 'headcount')
shutil.copytree(os.path.join(REPO, 'tools', 'headcount'), C4)
sys.path.insert(0, os.path.join(C4, 'build'))
from rooms import full
from solver import solve
from fxclass import obstructions
from heads import U
O = sys.argv[1]
only = sys.argv[2:]
rec = json.load(open(os.path.join(REPO, 'tools', 'headcount', 'fx', 'solved.json')))
cr = json.load(open(os.path.join(C4, 'crops.json')))

def heads(rects, fx):
    try:
        a = solve(rects, fx); b = solve(rects, [])
    except ValueError:  # too small for the 1 ft inset grid: closet rule, 1 head
        return [((rects[0][0] + rects[0][2]) / 2, (rects[0][1] + rects[0][3]) / 2)]
    fl = [x for x in a if isinstance(x, str)]
    a = [x for x in a if not isinstance(x, str)]
    if 'NOCLEAR' in fl or 'UNCOVERED' in fl:
        a = [x for x in b if not isinstance(x, str)]
    return a

rows = []
for u, d in U.items():
    if only and u not in only: continue
    src = os.path.join(C4, 'src', d['sheet'] + '.pdf')
    fx, _ = obstructions(src, os.path.join(C4, 'png', 'U_' + d['sheet'] + '-1.png'), cr[u])
    j = json.load(open(os.path.join(O, d['sheet'] + '_rooms.json')))
    rooms = [r for v in j['views'] for r in v['rooms']]
    hand = sum(len(heads(rs, fx)) for rs in full(u).values())
    recn = sum(1 for p in rec[u]['pts'] if p[2] in 'PIF')
    tag = [r for r in rooms if r['numbers']]
    unt = [r for r in rooms if not r['numbers'] and r['area_sf'] >= 10]
    nt = {r['name']: len(heads(r['rects'], fx)) for r in tag}
    nu = {f"{r['name']} {r['area_sf']}sf": len(heads(r['rects'], fx)) for r in unt}
    rows.append((u, recn, hand, sum(nt.values()), sum(nu.values())))
    print(f"{u:7s} record {recn:3d}  hand-rooms {hand:3d}  auto tagged {sum(nt.values()):3d}  + untagged>=10sf {sum(nu.values()):3d}   {nu}", flush=True)
print('TOTAL record', sum(r[1] for r in rows), 'hand', sum(r[2] for r in rows), 'auto tagged', sum(r[3] for r in rows), 'untagged', sum(r[4] for r in rows))
shutil.rmtree(os.path.dirname(C4), ignore_errors=True)
