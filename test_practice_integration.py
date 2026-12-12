from contextlib import closing
from datetime import date
from decimal import Decimal
import os
from time import perf_counter
import unittest
from unittest.mock import patch
from uuid import uuid4

import psycopg2

from database import get_connection
from material_calculator import calculate_material
from partner_discount_service import get_all_partners_with_discounts, get_partner_with_discount
from partner_list_ui import MainWindow
from practice_data import PartnerData, get_partner, get_partner_history, save_partner
from practice_windows import MaterialWindow, PartnerEditWindow, PartnerHistoryWindow


@unittest.skipUnless(os.getenv("PRACTICE_DB_TESTS") == "1", "Requires disposable seeded PostgreSQL")
class PracticeIntegrationTests(unittest.TestCase):
    def test_partner_persistence_refresh_and_search(self):
        token = uuid4().hex[:8]
        original = PartnerData(f"Пробный {token}", "ООО", 0, "", "", "", f"{token}@example.test", "771234567899")
        key = save_partner(original)
        self.addCleanup(self.delete_test_partner, key)
        self.assertEqual(get_partner(key)["name"], original.name)
        edited = PartnerData(f"Новый {token}", "АО", 7, "Адрес", "Директор", "123", original.email, original.inn)
        self.assertEqual(save_partner(edited, key), key)
        self.assertEqual(get_partner(key)["rating"], "7")
        rows = get_all_partners_with_discounts(search=token)
        self.assertEqual([(row["partner_id"], row["partner_name"]) for row in rows], [(key, edited.name)])
        self.assertEqual(get_partner_with_discount(key)["discount_percent"], 0)

    @staticmethod
    def delete_test_partner(key):
        with closing(get_connection()) as db, db, db.cursor() as cursor:
            cursor.execute("DELETE FROM partners WHERE partner_id = %s", (key,))

    def test_history_and_material_lookup(self):
        rows = get_partner_history(1)
        self.assertEqual([(quantity, sale_day) for _, quantity, sale_day in rows], [(Decimal(2), date(2023, 10, 25))])
        self.assertEqual(calculate_material(1, 1, 100, 2, 1), 252)
        self.assertEqual(calculate_material(999, 1, 100, 2, 1), -1)

    def test_database_enforces_foreign_keys(self):
        with closing(get_connection()) as db:
            with self.assertRaises(psycopg2.errors.ForeignKeyViolation):
                with db, db.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO sales_history (partner_id, product_id, sale_date, quantity, amount) VALUES (%s, %s, %s, %s, %s)",
                        (999_999, 101, date(2023, 10, 25), 1, Decimal(1)),
                    )

    def test_100_filtered_reads(self):
        start = perf_counter()
        for _ in range(100):
            self.assertEqual(len(get_all_partners_with_discounts()), 5)
        print(f"100 board reads: {perf_counter() - start:.2f} s")

    def test_ui_navigation_edit_history_and_materials(self):
        root = MainWindow()
        self.addCleanup(root.destroy)
        root.withdraw()
        root.update_idletasks()
        root.set_selection(1)
        self.assertEqual(str(root.history_action["state"]), "normal")
        root.open_history()
        history = next(child for child in root.winfo_children() if isinstance(child, PartnerHistoryWindow))
        self.assertEqual(history.tree.item(history.tree.get_children()[0], "values")[1:], ("2", "25.10.2023"))
        history.destroy()
        root.edit_selected()
        editor = next(child for child in root.winfo_children() if isinstance(child, PartnerEditWindow))
        self.assertEqual(editor.partner_id, 1)
        self.assertEqual(editor.fields["name"].get(), get_partner(1)["name"])
        editor.fields["rating"].set("-1")
        with patch("practice_windows.messagebox.showerror") as warning:
            editor.save()
            warning.assert_called_once()
        with patch("practice_windows.messagebox.askyesno", return_value=False) as confirm:
            editor.go_back()
            confirm.assert_called_once()
        self.assertTrue(editor.winfo_exists())
        editor.destroy()
        self.assertEqual(root.selected_id, 1)

        root.open_editor()
        new_card = next(child for child in root.winfo_children() if isinstance(child, PartnerEditWindow))
        token = uuid4().hex[:8]
        for field, value in {
            "name": f"UI {token}", "inn": "771234567898", "email": f"{token}@example.test",
            "partner_type": "ООО",
        }.items():
            new_card.fields[field].set(value)
        with patch("practice_windows.messagebox.showinfo") as info:
            new_card.save()
            info.assert_called_once()
        new_id = next(item for item, name in root.partner_names.items() if name == f"UI {token}")
        self.addCleanup(self.delete_test_partner, new_id)
        self.assertEqual(root.selected_id, new_id)

        window = MaterialWindow(root)
        for label, value in (
            ("Тип продукции", next(iter(window.products))), ("Тип материала", next(iter(window.materials))),
            ("Количество изделий", "100"), ("Параметр 1", "2"), ("Параметр 2", "1"),
        ):
            window.inputs[label].set(value)
        window.compute()
        self.assertEqual(window.result["text"], "Расход: 252 ед.")
        window.inputs["Параметр 2"].set("-1")
        with patch("practice_windows.messagebox.showerror") as error:
            window.compute()
            error.assert_called_once()
        self.assertEqual(window.result["text"], "Расход: —")
