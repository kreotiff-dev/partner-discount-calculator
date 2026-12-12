from contextlib import closing
from dataclasses import astuple, dataclass
from datetime import date
from decimal import Decimal
import re

from database import get_connection


PARTNER_TYPES = ("ЗАО", "ООО", "ИП", "АО", "ПАО", "ОАО", "Другое")


class PartnerNotFound(LookupError):
    pass


@dataclass(frozen=True)
class PartnerData:
    name: str
    partner_type: str
    rating: int
    address: str
    director: str
    phone: str
    email: str
    inn: str


def validate_partner(values: dict[str, str]) -> PartnerData:
    fields = {key: value.strip() for key, value in values.items()}
    for key, label, maximum in (
        ("name", "Наименование", 200), ("address", "Адрес", 500),
        ("director", "ФИО директора", 200), ("phone", "Телефон", 30),
        ("email", "Email", 254),
    ):
        if len(fields[key]) > maximum:
            raise ValueError(f"{label}: сократите значение до {maximum} символов.")
    if not fields["name"]:
        raise ValueError("Укажите наименование партнёра.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", fields["email"]):
        raise ValueError("Укажите email в формате name@example.ru.")
    if not re.fullmatch(r"[0-9]{10}(?:[0-9]{2})?", fields["inn"]):
        raise ValueError("Введите ИНН из 10 или 12 цифр.")
    if fields["partner_type"] not in PARTNER_TYPES:
        raise ValueError("Выберите тип партнёра из списка.")
    raw_rating = fields.pop("rating")
    try:
        if not re.fullmatch(r"[0-9]+", raw_rating):
            raise ValueError
        rating = int(raw_rating)
    except ValueError as error:
        raise ValueError("Рейтинг должен быть целым числом от 0.") from error
    if not 0 <= rating <= 2_147_483_647:
        raise ValueError("Рейтинг должен быть целым числом от 0 до 2147483647.")
    return PartnerData(rating=rating, **fields)


def get_partner(partner_id: int) -> dict[str, str]:
    with closing(get_connection()) as db, db.cursor() as cursor:
        cursor.execute(
            """
            SELECT partner_name, partner_type, COALESCE(rating, 0), legal_address,
                   director, phone, email, inn
            FROM partners WHERE partner_id = %s
            """,
            (partner_id,),
        )
        row = cursor.fetchone()
    if row is None:
        raise PartnerNotFound(partner_id)
    values = dict(zip(PartnerData.__dataclass_fields__, map(str, row)))
    # PostgreSQL may return old ratings as Decimal('10.0'); keep fractional values intact.
    values["rating"] = format(Decimal(row[2]).normalize(), "f")
    return values


def save_partner(partner: PartnerData, partner_id: int | None = None) -> int:
    with closing(get_connection()) as db, db, db.cursor() as cursor:
        if partner_id is None:
            cursor.execute(
                """
                INSERT INTO partners
                    (partner_name, partner_type, rating, legal_address, director, phone, email, inn)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING partner_id
                """,
                astuple(partner),
            )
        else:
            cursor.execute(
                """
                UPDATE partners
                SET partner_name = %s, partner_type = %s, rating = %s, legal_address = %s,
                    director = %s, phone = %s, email = %s, inn = %s
                WHERE partner_id = %s
                RETURNING partner_id
                """,
                (*astuple(partner), partner_id),
            )
        row = cursor.fetchone()
        if row is None:
            raise PartnerNotFound(partner_id)
        return row[0]


def get_partner_history(partner_id: int) -> list[tuple[str, Decimal, date]]:
    with closing(get_connection()) as db, db.cursor() as cursor:
        cursor.execute(
            """
            SELECT p.product_name, s.quantity, s.sale_date
            FROM sales_history s
            JOIN products p ON p.product_id = s.product_id
            WHERE s.partner_id = %s
            ORDER BY s.sale_date DESC, s.sale_id DESC
            """,
            (partner_id,),
        )
        return cursor.fetchall()


def get_material_rates(product_type_id: int, material_type_id: int) -> tuple[Decimal, Decimal] | None:
    with closing(get_connection()) as db, db.cursor() as cursor:
        cursor.execute(
            """
            SELECT p.coefficient, m.defect_percent
            FROM product_types p CROSS JOIN material_types m
            WHERE p.product_type_id = %s AND m.material_type_id = %s
            """,
            (product_type_id, material_type_id),
        )
        return cursor.fetchone()


def get_calculator_choices() -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    with closing(get_connection()) as db, db.cursor() as cursor:
        cursor.execute("SELECT product_type_id, name FROM product_types ORDER BY product_type_id")
        products = cursor.fetchall()
        cursor.execute("SELECT material_type_id, name FROM material_types ORDER BY material_type_id")
        materials = cursor.fetchall()
    return products, materials
