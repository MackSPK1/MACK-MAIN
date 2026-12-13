"""Stop hard when plan sheets are missing. A solve that can't see the sheets must not run, skip or half-finish."""
import os, sys
HOW = ("Plan sheets are not in git. Get them before running:\n"
       "  python3 build/extract_src.py <Rev 3 markup or coverage PDF> [...]   (rebuilds src/ and png/)\n"
       "  or pull the GMP sheets from the bid folder into src/ and render png/ at 144 dpi.\n"
       "See CLAUDE.md, 'Plan sheets are not in git'.")
def need(paths, what='this run'):
    miss=[p for p in paths if not os.path.exists(p)]
    if miss:
        sys.stderr.write(f"\nSTOP: {what} can't run. {len(miss)} plan sheet file(s) missing:\n"
                         + ''.join(f'  - {os.path.relpath(p)}\n' for p in miss) + HOW + '\n\n')
        sys.exit(2)
