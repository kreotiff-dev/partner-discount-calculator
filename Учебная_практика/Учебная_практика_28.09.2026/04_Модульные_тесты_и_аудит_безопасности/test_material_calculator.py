from decimal import Decimal
import unittest

from material_calculator import calculate_material


def example_lookup(product_id, material_id):
    return (Decimal("1.2"), Decimal("5")) if (product_id, material_id) == (1, 1) else None


class MaterialCalculatorTests(unittest.TestCase):
    def calculate(self, *args):
        return calculate_material(*args, lookup=example_lookup)

    def test_standard_quantity_and_defects(self):
        self.assertEqual(self.calculate(1, 1, 100, 2, 1), 252)

    def test_rounds_up(self):
        self.assertEqual(self.calculate(1, 1, 1, 1, 1), 2)

    def test_exact_decimal_does_not_round_to_next_integer(self):
        self.assertEqual(self.calculate(1, 1, 50, 0.1, 100), 630)

    def test_unknown_type(self):
        for product, material in ((999, 1), (1, 999)):
            with self.subTest(product=product, material=material):
                self.assertEqual(self.calculate(product, material, 1, 1, 1), -1)

    def test_rejects_nonpositive_or_nonfinite_dimensions(self):
        for first, second in ((-1, 1), (1, -1), (0, 1), (1, float("inf")), (float("nan"), 1)):
            with self.subTest(first=first, second=second):
                self.assertEqual(self.calculate(1, 1, 1, first, second), -1)

    def test_rejects_nonpositive_or_noninteger_quantities(self):
        for quantity in (0, -1, 1.5, True):
            with self.subTest(quantity=quantity):
                self.assertEqual(self.calculate(1, 1, quantity, 1, 1), -1)

    def test_invalid_inputs_skip_database_lookup(self):
        def unexpected_lookup(*_):
            self.fail("Invalid dimensions should not trigger a database query")
        self.assertEqual(calculate_material(1, 1, 4, "-", 2, lookup=unexpected_lookup), -1)


if __name__ == "__main__":
    unittest.main()
