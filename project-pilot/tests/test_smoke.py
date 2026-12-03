from decimal import Decimal

from pilot_app.catalog import Catalog
from pilot_app.orders import OrderLine, calculate_total
from pilot_app.validation import validate_quantity


def test_calculate_total_without_discount() -> None:
    lines = [OrderLine("BOOK", Decimal("12.50"), 2)]

    assert calculate_total(lines) == Decimal("25.00")


def test_validate_positive_quantity() -> None:
    assert validate_quantity(2) == 2


def test_catalog_returns_existing_product() -> None:
    catalog = Catalog({"BOOK": "Libro"})

    assert catalog.get_product("BOOK") == "Libro"
