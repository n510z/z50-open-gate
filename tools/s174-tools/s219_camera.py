"""One stock WI 4K30 take using the S213 checks, no firmware or memory writes."""

import argparse
from pathlib import Path

from s213_camera import FIELDS, record

# Fixed reads of the queue metadata seen in S216 and S218. No pointer chasing.
EXTRA = {
    "grid_fifo": (0xC23341F4, 3),
    "wi_bank": (0xC1D774BC, 7),
    "wi_cache": (0xC1D77258, 3),
}

# S222: put fixed reads around the IIP poll. Each USB transfer has its own
# time stamps. Equal endpoints cannot rule out intervening completions.
RETURNS = {
    "capture": FIELDS["capture"],
    "jobs": FIELDS["jobs"],
    "pending_before": (0xC18C0650, 1),
    "iip": FIELDS["iip"],
    "pending_after": (0xC18C0650, 1),
    "other_pending": (0xC18C06B8, 1),
    **FIELDS,
    **EXTRA,
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--returns", action="store_true", help="S222 observe both WI return counters"
    )
    mode.add_argument(
        "--burst",
        action="store_true",
        help="Time counter transitions between queue samples",
    )
    args = parser.parse_args()
    if args.burst:
        record(args.camera, burst_seconds=0.18)
    elif args.returns:
        record(args.camera, fields=RETURNS)
    else:
        record(args.camera, fields={**FIELDS, **EXTRA})
