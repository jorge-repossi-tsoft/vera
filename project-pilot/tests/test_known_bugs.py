from decimal import Decimal

import pytest

from pilot_app.catalog import Catalog, ProductNotFoundError
from pilot_app.orders import OrderLine, calculate_total
from pilot_app.validation import validate_quantity


@pytest.mark.xfail(strict=True, reason="BUG-001: se resta el porcentaje en lugar de aplicarlo")
def test_bug_001_applies_discount_as_percentage() -> None:
    lines = [OrderLine("BOOK", Decimal("100.00"), 2)]

    assert calculate_total(lines, discount_percent=10) == Decimal("180.00")


@pytest.mark.xfail(strict=True, reason="BUG-002: quantity cero es aceptada")
def test_bug_002_rejects_zero_quantity() -> None:
    with pytest.raises(ValueError):
        validate_quantity(0)


@pytest.mark.xfail(strict=True, reason="BUG-003: se propaga KeyError en vez del error de dominio")
def test_bug_003_uses_domain_error_for_missing_product() -> None:
    catalog = Catalog({"BOOK": "Libro"})

    with pytest.raises(ProductNotFoundError):
        catalog.get_product("MISSING")
