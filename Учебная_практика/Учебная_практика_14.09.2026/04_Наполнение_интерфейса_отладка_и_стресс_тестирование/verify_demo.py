from contextlib import closing
from time import perf_counter
import unittest

from database import get_connection
from partner_discount_service import get_all_partners_with_discounts, get_partner_with_discount
from partner_list_ui import PartnerListApplication


EXPECTED = {
    "ООО Проверка 0%": (0, 0),
    "ООО Проверка 5%": (10_000, 5),
    "ООО Проверка 10%": (50_000, 10),
    "ООО Проверка 15%": (300_000, 15),
}


class PracticeDemoTests(unittest.TestCase):
    def test_database_results_and_repeated_loading(self) -> None:
        with closing(get_connection()) as connection:
            start = perf_counter()
            for _ in range(100):
                rows = get_all_partners_with_discounts(connection)
                by_name = {row["partner_name"]: row for row in rows}
                actual = {
                    name: (by_name[name]["total_quantity"], by_name[name]["discount_percent"])
                    for name in EXPECTED
                }
                self.assertEqual(actual, EXPECTED)
            elapsed = perf_counter() - start

            for name, result in EXPECTED.items():
                with self.subTest(partner=name):
                    row = get_partner_with_discount(by_name[name]["partner_id"], connection)
                    self.assertIsNotNone(row)
                    self.assertEqual((row["total_quantity"], row["discount_percent"]), result)

        print(f"100 чтений списка из PostgreSQL за {elapsed:.2f} с")

    def test_rendered_cards_display_the_database_values(self) -> None:
        app = PartnerListApplication()
        self.addCleanup(app.destroy)
        app.withdraw()
        app.update_idletasks()

        cards = {}
        for card in app.cards_frame.winfo_children():
            children = card.winfo_children()
            if children:
                information, discount = children
                title = information.winfo_children()[0].cget("text")
                cards[title] = discount.cget("text")

        for name, (_, discount) in EXPECTED.items():
            with self.subTest(partner=name):
                self.assertEqual(cards.get(app.format_partner_title(name)), f"{discount}%")


if __name__ == "__main__":
    unittest.main(verbosity=2)
