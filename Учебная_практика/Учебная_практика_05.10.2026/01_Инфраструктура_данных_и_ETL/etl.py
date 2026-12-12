import argparse
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
import io
from pathlib import Path

import psycopg2


PARTNER_TYPES = {"ЗАО", "ООО", "ИП", "АО", "ПАО", "ОАО"}
DATE_FORMATS = ("%d.%m.%Y", "%Y/%m/%d", "%Y-%m-%d", "%d-%m-%Y", "%Y.%m.%d")


def rows(path):
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1251")
    return csv.DictReader(io.StringIO(text, newline=""))


def normalize_date(value):
    for pattern in DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), pattern).date()
        except ValueError:
            continue
    raise ValueError(f"Недопустимый формат даты: {value!r}.")


def prepare(directory):
    partners = []
    products = []
    sales = []
    rejects = []
    for row in rows(directory / "partners_raw.csv"):
        name = " ".join(row["partner_name"].split())
        prefix = name.split(" ", 1)[0]
        kind = prefix if prefix in PARTNER_TYPES else "Другое"
        partners.append((int(row["partner_id"]), name, row["inn"].strip(), row["email"].strip().lower(), kind))
    for row in rows(directory / "products_raw.csv"):
        name = " ".join(row["product_name"].split())
        products.append((int(row["product_id"]), name, Decimal(row["price"].strip())))
    partner_ids = {row[0] for row in partners}
    product_ids = {row[0] for row in products}
    for row in rows(directory / "sales_history_raw.csv"):
        sale_id = int(row["sale_id"])
        partner_id = int(row["partner_id"])
        product_id = int(row["product_id"])
        if partner_id not in partner_ids:
            rejects.append((sale_id, "неизвестный partner_id"))
            continue
        if product_id not in product_ids:
            rejects.append((sale_id, "неизвестный product_id"))
            continue
        sales.append((
            sale_id, partner_id, product_id, normalize_date(row["sale_date"]),
            int(row["quantity"]), Decimal(row["amount"].strip()),
        ))
    return partners, products, sales, rejects


def import_rows(db, partners, products, sales):
    with db, db.cursor() as cursor:
        cursor.execute("LOCK TABLE partners, products, sales_history IN SHARE ROW EXCLUSIVE MODE")
        cursor.executemany(
            """
            INSERT INTO partners (partner_id, partner_name, inn, email, partner_type)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (partner_id) DO UPDATE SET partner_name = excluded.partner_name,
                inn = excluded.inn, email = excluded.email, partner_type = excluded.partner_type
            """,
            partners,
        )
        cursor.executemany(
            """
            INSERT INTO products (product_id, product_name, current_unit_price)
            VALUES (%s, %s, %s)
            ON CONFLICT (product_id) DO UPDATE SET product_name = excluded.product_name,
                current_unit_price = excluded.current_unit_price
            """,
            products,
        )
        cursor.executemany(
            """
            INSERT INTO sales_history (sale_id, partner_id, product_id, sale_date, quantity, amount)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (sale_id) DO UPDATE SET partner_id = excluded.partner_id,
                product_id = excluded.product_id, sale_date = excluded.sale_date,
                quantity = excluded.quantity, amount = excluded.amount
            """,
            sales,
        )
        # The CSV supplies explicit IDs. Advance, but do not reset, each identity sequence.
        cursor.execute("""
            SELECT setval('partners_partner_id_seq', greatest(
                (SELECT last_value FROM partners_partner_id_seq),
                coalesce((SELECT max(partner_id) FROM partners), 1)
            )),
            setval('products_product_id_seq', greatest(
                (SELECT last_value FROM products_product_id_seq),
                coalesce((SELECT max(product_id) FROM products), 1)
            )),
            setval('sales_history_sale_id_seq', greatest(
                (SELECT last_value FROM sales_history_sale_id_seq),
                coalesce((SELECT max(sale_id) FROM sales_history), 1)
            ))
        """)


def main():
    parser = argparse.ArgumentParser(description="Очистка и импорт CSV практики.")
    parser.add_argument("--input-dir", required=True, type=Path)
    arguments = parser.parse_args()
    partners, products, sales, rejects = prepare(arguments.input_dir)
    db = psycopg2.connect("", connect_timeout=4)
    try:
        import_rows(db, partners, products, sales)
    finally:
        db.close()
    print(f"Партнёры: {len(partners)}. Товары: {len(products)}. Продажи: {len(sales)}.")
    for sale_id, reason in rejects:
        print(f"Пропущена продажа {sale_id}: {reason}.")
    if rejects:
        print("Причины пропусков:", dict(Counter(reason for _, reason in rejects)))


if __name__ == "__main__":
    main()
