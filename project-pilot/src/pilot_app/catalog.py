"""Catálogo de productos del proyecto piloto."""


class ProductNotFoundError(LookupError):
    """Indica que el SKU solicitado no existe."""


class Catalog:
    def __init__(self, products: dict[str, str]) -> None:
        self._products = dict(products)

    def get_product(self, sku: str) -> str:
        """Obtiene un producto por SKU.

        BUG-003: un SKU desconocido debería convertirse en
        `ProductNotFoundError`, pero actualmente propaga `KeyError`.
        """

        return self._products[sku]
