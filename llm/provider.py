from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ProviderError(RuntimeError):
    pass


def _truthy(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def load_local_env() -> None:
    """Carga el .env de VERA sin imprimir valores ni sobreescribir el proceso."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        return
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        name = name.strip()
        value = value.strip()
        if value.startswith(("\"", "'")) and value.endswith(value[0]):
            value = value[1:-1]
        if name and name not in os.environ:
            os.environ[name] = value


def enabled() -> bool:
    load_local_env()
    return _truthy(os.getenv("VERA_LLM_ENABLED"))


@dataclass
class SimulatedProvider:
    """Proveedor determinista para tests; nunca accede a la red."""

    responses: list[dict[str, Any]] = field(default_factory=list)
    fail_with: Exception | None = None
    calls: list[dict[str, str]] = field(default_factory=list)

    def complete(self, model: str, system: str, user: str, evidence_files: list[str] | None = None) -> dict[str, Any]:
        self.calls.append({"model": model, "system": system, "user": user})
        if self.fail_with:
            raise ProviderError(str(self.fail_with)) from self.fail_with
        if self.responses:
            return self.responses.pop(0)
        files = (evidence_files or ["README.md"])[:1]
        return {"json": {"proposals": [{
            "name": "revisar-limite-observado",
            "purpose": "Revisar un limite del programa observado en la evidencia.",
            "scope": files,
            "evidence": [f"{files[0]}: evidencia incluida en el dossier"],
            "change": "Confirmar el contrato del modulo y separar la responsabilidad si corresponde.",
            "plan": ["Revisar consumidores", "Agregar una prueba del contrato", "Aplicar el cambio solo despues de validar el flujo"],
            "category": "maintainability",
            "impact": "Reduce deuda tecnica y facilita cambios futuros.",
            "effort": "medium",
            "confidence": 0.65,
            "risk": "low",
            "verification": ["Ejecutar los checks del modulo", "Repetir el analisis"],
        }]}, "usage": {"input_tokens": max(1, len(user) // 4), "output_tokens": 90}}


class AzureOpenAIProvider:
    def __init__(self, api_key: str, endpoint: str, api_version: str):
        try:
            from openai import AzureOpenAI  # type: ignore
        except ImportError as error:
            raise ProviderError("El SDK openai no esta instalado") from error
        if not endpoint:
            raise ProviderError("Falta VERA_AZURE_OPENAI_ENDPOINT o AZURE_OPENAI_ENDPOINT")
        self.client = AzureOpenAI(api_key=api_key, azure_endpoint=endpoint, api_version=api_version)

    def complete(self, model: str, system: str, user: str, evidence_files: list[str] | None = None) -> dict[str, Any]:
        del evidence_files
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                response_format={"type": "json_object"},
                max_tokens=4096,
            )
            text = response.choices[0].message.content or ""
            parsed = json.loads(text)
        except Exception as error:
            raise ProviderError(f"Fallo el proveedor Azure OpenAI: {error}") from error
        usage = getattr(response, "usage", None)
        return {"json": parsed, "usage": {
            "input_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
            "output_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
            "cache_read_tokens": int(getattr(getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0) or 0),
        }}


class AnthropicProvider:
    def __init__(self, api_key: str):
        try:
            import anthropic  # type: ignore
        except ImportError as error:
            raise ProviderError("El SDK anthropic no esta instalado") from error
        self.client = anthropic.Anthropic(api_key=api_key)

    def complete(self, model: str, system: str, user: str, evidence_files: list[str] | None = None) -> dict[str, Any]:
        del evidence_files
        try:
            response = self.client.messages.create(model=model, max_tokens=4096, system=system, messages=[{"role": "user", "content": user}])
            text = "".join(getattr(block, "text", "") for block in getattr(response, "content", []))
            parsed = json.loads(text)
        except Exception as error:
            raise ProviderError(f"Fallo el proveedor Anthropic: {error}") from error
        usage = getattr(response, "usage", None)
        return {"json": parsed, "usage": {
            "input_tokens": int(getattr(usage, "input_tokens", 0) or 0),
            "output_tokens": int(getattr(usage, "output_tokens", 0) or 0),
            "cache_read_tokens": int(getattr(usage, "cache_read_input_tokens", 0) or 0),
        }}


def provider_from_env() -> tuple[str, Any]:
    load_local_env()
    provider_name = os.getenv("VERA_LLM_PROVIDER", os.getenv("LLM_PROVIDER", "azure_openai")).strip().lower()
    api_key = os.getenv("VERA_LLM_API_KEY") or os.getenv("LLM_API_KEY") or os.getenv("AZURE_OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ProviderError("Falta la clave del proveedor; se esperaba VERA_LLM_API_KEY")
    if provider_name in {"azure", "azure_openai", "openai"}:
        endpoint = os.getenv("VERA_AZURE_OPENAI_ENDPOINT") or os.getenv("AZURE_OPENAI_ENDPOINT")
        return "azure_openai", AzureOpenAIProvider(api_key, endpoint or "", os.getenv("VERA_AZURE_OPENAI_API_VERSION", os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")))
    if provider_name == "anthropic":
        return "anthropic", AnthropicProvider(api_key)
    raise ProviderError(f"Proveedor LLM no soportado: {provider_name}")
