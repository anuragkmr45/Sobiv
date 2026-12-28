"""Count parcel units from a local CSV. No third-party packages needed."""
import csv
import sys
from pathlib import Path


def total_units(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != ["sku", "units"]:
        raise ValueError("Expected the header sku,units")
    total = 0
    for number, row in enumerate(rows, start=2):
        if len(row) != 2 or not row[0].strip():
            raise ValueError(f"Row {number} has invalid fields")
        units = row[1]
        if not units.isascii() or not units.isdigit():
            raise ValueError(f"Row {number} has invalid units")
        total += int(units)
    return total


def main(args):
    if len(args) != 1:
        print("Pass one CSV path", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open(encoding="utf-8", newline="") as stream:
            count = total_units(stream)
    except (OSError, csv.Error, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Total units = {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
