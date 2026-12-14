"""Entry point: python3 -I tools/roomfinder/find_rooms.py SHEET.pdf [options]   (see README.md)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder; add ours back

from roomfinder.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
