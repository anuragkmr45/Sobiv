# Parcel Count

A local Python CLI sums units from a CSV shipping list.
It reads one file and prints a total. It never changes the input.

## Start here

- [CLI and validation](tally.py) handle input, totals and errors.
- [Tests](test_tally.py) cover success and invalid quantities.
- [Trace a total](trace-total.md) for a disputed result.

## Check from this directory

Use Python 3.9 or newer. No packages or account are required.

- Try `python3 -B tally.py samples/orders.csv`.
- Run `python3 -B -m unittest -v` for the complete suite.

## Keep these guarantees

Use the synthetic files in [samples](samples/).
Reject negative units. Never print a partial total on failure.
If the CSV format changes, update parser, fixtures and tests together.
Report commands run, observed results and any remaining gaps.
