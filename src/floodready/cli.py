"""Command-line interface for FloodReady.

Usage:
    floodready assess --rain-mm 80 --river-cm 260 --bankfull-cm 300
    floodready gobag --adults 2 --children 1 --elderly 1 --pets 1 --medical
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__
from .core import (
    assess_flood_risk,
    build_go_bag,
    render_assessment_text,
    render_go_bag_text,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="floodready",
        description=(
            "Offline flood preparedness toolkit for households. "
            "Preparedness aid only — official BMKG/BPBD warnings take precedence."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    assess = sub.add_parser(
        "assess", help="Assess alert level from rainfall and river level"
    )
    assess.add_argument(
        "--rain-mm", type=float, required=True,
        help="rainfall in mm over 24 hours (0-2000)",
    )
    assess.add_argument(
        "--river-cm", type=float, required=True,
        help="current river level in cm (0-5000)",
    )
    assess.add_argument(
        "--bankfull-cm", type=float, default=300.0,
        help="bankfull/siaga threshold for your gauge in cm (default: 300)",
    )
    assess.add_argument(
        "--upstream-rain-mm", type=float, default=None,
        help="optional upstream (hulu) rainfall in mm over 24 hours (0-2000)",
    )
    assess.add_argument("--json", action="store_true", help="output JSON")

    gobag = sub.add_parser(
        "gobag", help="Generate a go-bag (tas siaga bencana) checklist"
    )
    gobag.add_argument("--adults", type=int, default=1, help="adults (0-50, default 1)")
    gobag.add_argument("--children", type=int, default=0, help="children (0-50)")
    gobag.add_argument("--elderly", type=int, default=0, help="elderly members (0-50)")
    gobag.add_argument("--pets", type=int, default=0, help="pets (0-50)")
    gobag.add_argument(
        "--medical", action="store_true",
        help="household has ongoing medical needs / personal medication",
    )
    gobag.add_argument(
        "--days", type=int, default=3, help="days to prepare for (1-14, default 3)"
    )
    gobag.add_argument(
        "--format", choices=("text", "json", "markdown"), default="text",
        help="output format (default: text)",
    )
    gobag.add_argument("--json", action="store_true", help="output JSON (alias)")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "assess":
            result = assess_flood_risk(
                rain_mm=args.rain_mm,
                river_cm=args.river_cm,
                bankfull_cm=args.bankfull_cm,
                upstream_rain_mm=args.upstream_rain_mm,
            )
            if args.json:
                print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
            else:
                print(render_assessment_text(result))
            return 0

        if args.command == "gobag":
            bag = build_go_bag(
                adults=args.adults,
                children=args.children,
                elderly=args.elderly,
                pets=args.pets,
                medical_needs=args.medical,
                days=args.days,
            )
            fmt = "json" if args.json else args.format
            if fmt == "json":
                print(json.dumps(bag.to_dict(), indent=2, ensure_ascii=False))
            else:
                print(render_go_bag_text(bag, markdown=(fmt == "markdown")))
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    parser.error(f"unknown command: {args.command}")  # pragma: no cover
    return 2  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
