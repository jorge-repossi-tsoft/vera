"""Reglas de cálculo de pedidos.

El descuento contiene BUG-001 de forma intencional para que el sistema de
análisis tenga un caso reproducible en una etapa posterior.
"""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


MONEY = Decimal("0.01")


@dataclass(frozen=True)
class OrderLine:
    sku: str
    unit_price: Decimal
    quantity: int


def calculate_total(lines: list[OrderLine], discount_percent: int = 0) -> Decimal:
    """Calcula el total de un pedido.

    El contrato espera que `discount_percent` sea un porcentaje entre 0 y 100.
    BUG-001: la implementación resta el valor del porcentaje en lugar de
    calcular ese porcentaje sobre el subtotal.
    """

    if not 0 <= discount_percent <= 100:
        raise ValueError("discount_percent debe estar entre 0 y 100")

    subtotal = sum(
        (line.unit_price * line.quantity for line in lines),
        start=Decimal("0"),
    )
    discount = Decimal(str(discount_percent))
    return (subtotal - discount).quantize(MONEY, rounding=ROUND_HALF_UP)
