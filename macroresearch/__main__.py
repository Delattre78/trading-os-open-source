"""Command-line interface for the macroeconomic comparison tool."""

import argparse
import csv
import json
import sys
from datetime import date, datetime, timezone

from .data import CATALOG, DataError, compare


def display_number(value):
    if value is None:
        return "—"
    return f"{value:,.3f}".rstrip("0").rstrip(".")


def render(name, rows, output_format, output):
    series = CATALOG[name]
    metadata = {
        "indicator": name, "unit": series.unit,
        "frequency": "monthly" if series.monthly else "annual",
        "series": series.code, "source": series.source,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if output_format == "json":
        json.dump({**metadata, "observations": rows}, output, allow_nan=False, indent=2)
        print(file=output)
    elif output_format == "csv":
        writer = csv.DictWriter(output, fieldnames=["period", "us", "euro_area", *metadata], lineterminator="\n")
        writer.writeheader()
        writer.writerows({**row, **metadata} for row in rows)
    else:
        print(f"{series.title} ({series.unit})", file=output)
        print(f"{'Period':<8} {'United States':>24} {'Euro area':>24}", file=output)
        for row in rows:
            print(f"{row['period']:<8} {display_number(row['us']):>24} "
                  f"{display_number(row['euro_area']):>24}", file=output)
        print(f"Source: {series.source}", file=output)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m macroresearch",
                                     description="Compare the United States and the euro area.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="show available indicators")
    query = commands.add_parser("compare", help="fetch one series for both regions")
    query.add_argument("indicator", choices=CATALOG)
    query.add_argument("--start", type=int, default=date.today().year - 4, metavar="YEAR")
    query.add_argument("--end", type=int, default=date.today().year, metavar="YEAR")
    query.add_argument("--format", choices=("table", "csv", "json"), default="table")
    args = parser.parse_args(argv)
    if args.command == "list":
        for name, series in CATALOG.items():
            print(f"{name:<14} {series.title} ({series.unit})")
        return 0
    try:
        rows = compare(args.indicator, args.start, args.end)
        render(args.indicator, rows, args.format, sys.stdout)
    except (DataError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
