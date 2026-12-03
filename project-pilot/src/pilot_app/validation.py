"""Validaciones del dominio del piloto."""


def validate_quantity(quantity: int) -> int:
    """Valida la cantidad de una línea.

    El contrato espera una cantidad estrictamente positiva.
    BUG-002: la condición actual permite el valor cero.
    """

    if quantity < 0:
        raise ValueError("quantity no puede ser negativa")
    return quantity
