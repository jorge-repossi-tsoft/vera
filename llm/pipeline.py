from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

from .adapters import apply_reviews, proposal_dict
from .budget import BudgetExceeded, TokenBudget, budget_from_env
from .dossier import build_dossier
from .guard import validate_proposals
from .models import AIResult
from .prompts import SYSTEM_PROMPT, improvement_prompt, review_prompt
from .provider import ProviderError, enabled, provider_from_env


Progress = Callable[[str, str, int, int], None]


def run_pipeline(snapshot: dict[str, Any], root: Path, provider: Any | None = None, budget: TokenBudget | None = None, progress: Progress | None = None) -> AIResult:
    result = AIResult()
    if not enabled():
        result.warnings.append("La IA explicativa esta apagada por configuracion; no se envio codigo externo.")
        _report(progress, "IA", "IA no habilitada; se conserva el analisis determinista", 7, 10)
        return result
    result.requested = True
    budget = budget or budget_from_env()
    try:
        _report(progress, "IA", "Preparando evidencia redactada para la IA", 7, 10)
        dossier = build_dossier(snapshot, root)
        result.dossier_tokens_estimate = dossier.tokens_estimate
        result.files_sent = dossier.files_sent
        provider_name, provider = (provider_from_env() if provider is None else (os.getenv("VERA_LLM_PROVIDER", "custom"), provider))
        result.provider = provider_name
        _report(progress, "IA", f"Enviando evidencia acotada de {len(dossier.files_sent)} archivos", 8, 10)
        budget.reserve(dossier.tokens_estimate)
        improve_model = os.getenv("VERA_LLM_MODEL") or os.getenv("AZURE_OPENAI_DEPLOYMENT") or os.getenv("CODELOOM_MODEL_IMPROVE") or "gpt-4o"
        generated = provider.complete(improve_model, SYSTEM_PROMPT, improvement_prompt(dossier.content), dossier.files_sent)
        usage = generated.get("usage", {}) if isinstance(generated, dict) else {}
        budget.response(int(usage.get("output_tokens", 0) or 0), int(usage.get("cache_read_tokens", 0) or 0))
        raw = generated.get("json", generated) if isinstance(generated, dict) else generated
        if isinstance(raw, str):
            raw = json.loads(raw)
        proposals, dropped, warnings = validate_proposals(raw, set(dossier.files_sent))
        result.dropped += dropped
        result.warnings.extend(warnings)
        result.proposals = [proposal_dict(item, index) for index, item in enumerate(proposals, 1)]
        if result.proposals:
            _report(progress, "IA", f"Revisando {len(result.proposals)} propuesta(s) con evidencia real", 9, 10)
            review_input = dossier.tokens_estimate + max(1, sum(len(str(item)) for item in result.proposals) // 4)
            budget.reserve(review_input)
            review_model = os.getenv("VERA_LLM_MODEL_REVIEW") or os.getenv("CODELOOM_MODEL_REVIEW") or improve_model
            reviewed = provider.complete(review_model, SYSTEM_PROMPT, review_prompt(dossier.content, json.dumps(result.proposals, ensure_ascii=False)), dossier.files_sent)
            review_usage = reviewed.get("usage", {}) if isinstance(reviewed, dict) else {}
            budget.response(int(review_usage.get("output_tokens", 0) or 0), int(review_usage.get("cache_read_tokens", 0) or 0))
            review_raw = reviewed.get("json", reviewed) if isinstance(reviewed, dict) else reviewed
            if isinstance(review_raw, str):
                review_raw = json.loads(review_raw)
            apply_reviews(result.proposals, review_raw.get("reviews", []) if isinstance(review_raw, dict) else [])
        result.mode = "llm"
        _report(progress, "IA", "IA completada; propuestas listas para revisión humana", 9, 10)
    except (ProviderError, BudgetExceeded, ValueError, json.JSONDecodeError) as error:
        result.mode = "llm-degraded"
        result.warnings.append(str(error))
        result.proposals = []
        _report(progress, "IA degradada", f"La IA no pudo completar la etapa; continúa el análisis estático: {error}", 9, 10)
    except Exception as error:
        result.mode = "error"
        result.warnings.append(f"Fallo inesperado de la IA: {error}")
        result.proposals = []
        _report(progress, "IA degradada", "La IA tuvo un fallo inesperado; continúa el análisis estático", 9, 10)
    result.usage = asdict(budget.usage) if budget else {}
    result.usage.update({"max_calls": budget.max_calls, "max_input_tokens": budget.max_input_tokens} if budget else {})
    return result


def _report(progress: Progress | None, phase: str, message: str, current: int, total: int) -> None:
    if progress:
        progress(phase, message, current, total)
