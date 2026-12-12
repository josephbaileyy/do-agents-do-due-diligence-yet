"""Replay the frozen control into a scratch copy of its run directory."""

import argparse
from pathlib import Path

from run_cue_competence import summarize, verify_design

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    plan, cases = verify_design()
    result = summarize(args.out, plan, cases)
    print(result["statuses"], result["headroom"])
