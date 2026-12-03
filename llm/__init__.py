"""Capa LLM opcional de VERA.

La lectura determinista y las pruebas de runtime no dependen de este paquete.
"""

from .pipeline import AIResult, run_pipeline

__all__ = ["AIResult", "run_pipeline"]
