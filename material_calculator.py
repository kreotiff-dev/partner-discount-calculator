from collections.abc import Callable
from decimal import Decimal, DecimalException
from math import ceil

from practice_data import get_material_rates


def calculate_material(
    product_type_id: int,
    material_type_id: int,
    quantity: int,
    param_1: float | Decimal,
    param_2: float | Decimal,
    *,
    lookup: Callable[[int, int], tuple[Decimal, Decimal] | None] = get_material_rates,
) -> int:
    if any(type(value) is not int or value <= 0 for value in (product_type_id, material_type_id, quantity)):
        return -1
    try:
        first = Decimal(str(param_1))
        second = Decimal(str(param_2))
        if not (first.is_finite() and second.is_finite() and first > 0 and second > 0):
            return -1
    except (DecimalException, ValueError):
        return -1

    rates = lookup(product_type_id, material_type_id)
    if rates is None:
        return -1
    coefficient, defect_percent = rates
    try:
        # Decimal keeps values on an exact integer boundary before rounding upward.
        total = first * second * quantity * coefficient * (1 + defect_percent / Decimal(100))
        return ceil(total)
    except (DecimalException, ValueError, OverflowError):
        return -1
