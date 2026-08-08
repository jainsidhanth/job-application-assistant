"""Refresh backend/data/h1b_employers.csv from a manually downloaded disclosure dataset.

Usage:
    python scripts/refresh_h1b_data.py /path/to/downloaded_disclosure_data.csv

Download the source file yourself from either:
  - DOL OFLC LCA disclosure data (quarterly releases, most granular), or
  - the USCIS H-1B Employer Data Hub (annual)
and pass its path here. Run this manually, quarterly is a reasonable cadence — this is a
rough prior signal, not a hard filter, so it doesn't need to be live/automated.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from h1b_data import refresh_from_source  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    count = refresh_from_source(sys.argv[1])
    print(f"Refreshed h1b_employers.csv with {count} normalized employer rows.")
