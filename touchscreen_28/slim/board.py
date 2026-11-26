"""Route exchange and readback checks using this revision's placement."""
import argparse
from pathlib import Path
import sys
from carrier import HERE
sys.path.append(str(HERE.parent))
from pcb_layout import OUT, routes, router_input, board_output
from check_pcb import check

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--dsn",type=Path)
    args=parser.parse_args()
    if args.dsn:
        router_input(args.dsn)
    else:
        board_output(*routes(OUT/"carrier.ses"))
        check()
