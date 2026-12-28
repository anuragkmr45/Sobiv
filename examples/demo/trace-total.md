# Trace one shipment

Read the [guide](AGENTS.md). Work from the demo root.

1. Check the CSV header and the first disputed row.
2. Follow `total_units` in the [parser](tally.py).
3. Compare both synthetic inputs with the [tests](test_tally.py).

## Reproduce

- Run `python3 -B tally.py samples/orders.csv`.
  Expect `Total units = 5` and exit 0.
- Run `python3 -B tally.py samples/bad.csv`.
  Expect `Row 3 has invalid units` on stderr and exit 1.
  Standard output must stay empty.

Explain which row caused the result. Report a missing fixture or
unexpected output before proposing a change.
