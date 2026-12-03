# Proyecto piloto de análisis de software

Este proyecto es una aplicación Python pequeña y determinística para validar la Fase 0 de `prepare.md`.

El código contiene tres defectos intencionales. No son errores de la plataforma: sirven como casos conocidos para probar reproducción, clasificación, evidencia y métricas en fases posteriores.

## Requisitos

- Python 3.12, 3.13 o 3.14.
- pytest 8.x para ejecutar la suite.
- No requiere red, base de datos ni secretos.

## Ejecución

Desde esta carpeta:

```powershell
python -m pip install -e ".[test]"
python -m pytest
```

La suite base debe pasar. Los tres casos de defectos conocidos están marcados como `xfail(strict=True)`: fallan por diseño hasta que una fase posterior los corrija.

## Dominio

El piloto representa un catálogo y el cálculo de totales de pedidos:

- `pilot_app.orders`: suma de líneas y descuento porcentual.
- `pilot_app.validation`: validación de cantidades.
- `pilot_app.catalog`: consulta de productos.

## Defectos conocidos

| ID | Categoría | Comportamiento esperado | Comportamiento actual |
|---|---|---|---|
| `BUG-001` | rendimiento / funcionalidad | aplicar el porcentaje de descuento sobre el subtotal | resta el número del porcentaje directamente |
| `BUG-002` | datos e integridad | rechazar cantidades menores o iguales a cero | acepta cantidad `0` |
| `BUG-003` | confiabilidad / contrato | lanzar `ProductNotFoundError` | deja escapar un `KeyError` |

La corrección de estos defectos no pertenece a la Fase 0.
