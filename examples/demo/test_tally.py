import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tally import main, total_units


class ParcelCountTests(unittest.TestCase):
    def run_fixture(self, name):
        output, errors = io.StringIO(), io.StringIO()
        path = Path(__file__).parent / "samples" / name
        with redirect_stdout(output), redirect_stderr(errors):
            status = main([path])
        return status, output.getvalue(), errors.getvalue()

    def test_valid_input(self):
        self.assertEqual(self.run_fixture("orders.csv"), (0, "Total units = 5\n", ""))

    def test_bad_input_has_no_partial_total(self):
        self.assertEqual(self.run_fixture("bad.csv"), (1, "", "Row 3 has invalid units\n"))

    def test_zero_is_valid(self):
        self.assertEqual(total_units(io.StringIO("sku,units\nPEN,0\n")), 0)

    def test_header_order_matters(self):
        with self.assertRaisesRegex(ValueError, "Expected the header"):
            total_units(io.StringIO("units,sku\n3,PEN\n"))


if __name__ == "__main__":
    unittest.main()
