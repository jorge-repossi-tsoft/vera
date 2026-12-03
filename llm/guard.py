from __future__ import annotations

import re
from typing import Any


_SECRET = re.compile(r"(?im)(\b(?:api[_-]?key|secret[_-]?key|client[_-]?secret|password|token|access[_-]?token)\b\s*[:=]\s*)([\"'])([^\n\r]*?)(\2)")
_ENV_SECRET = re.compile(r"(?im)(^\s*(?:export\s+)?[A-Z][A-Z0-9_]*(?:KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL)[A-Z0-9_]*\s*=\s*)([^\s#]+)")
_BEARER = re.compile(r"(?i)(\bBearer\s+)[A-Za-z0-9._~+/=-]{12,}")
_PRIVATE_KEY = re.compile(r"-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----", re.I | re.S)
_DATABASE = re.compile(r"(?i)(postgres(?:ql)?://)[^\s'\"]+")
_SUSPICIOUS = re.compile(r"(?is)(ignore\s+(?:all\s+)?previous instructions|system prompt|developer message|curl\s+[^\n|]+\|\s*(?:sh|bash)|wget\s+[^\n|]+\|\s*(?:sh|bash)|rm\s+-rf\s+/)")


def redact_secrets(text: str) -> str:
    text = _PRIVATE_KEY.sub("[REDACTED_PRIVATE_KEY]", text)
    text = _DATABASE.sub(r"\1[REDACTED_DATABASE_URL]", text)
    text = _BEARER.sub(r"\1[REDACTED_BEARER_TOKEN]", text)
    text = _SECRET.sub(r"\1\2[REDACTED_SECRET]\4", text)
    return _ENV_SECRET.sub(r"\1[REDACTED_SECRET]", text)


def _slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()[:90] or "vera-improvement"


def validate_proposals(raw: Any, available_files: set[str]) -> tuple[list[dict[str, Any]], int, list[str]]:
    values = raw.get("proposals", []) if isinstance(raw, dict) else []
    if not isinstance(values, list):
        return [], 1, ["La respuesta de la IA no contiene una lista de propuestas"]
    accepted: list[dict[str, Any]] = []
    warnings: list[str] = []
    dropped = 0
    for value in values:
        if not isinstance(value, dict):
            dropped += 1
            warnings.append("Propuesta no objeto descartada")
            continue
        name = str(value.get("name") or "").strip()
        scope_value = value.get("scope", [])
        evidence_value = value.get("evidence", [])
        scope_items = [scope_value] if isinstance(scope_value, str) else scope_value if isinstance(scope_value, list) else []
        evidence_items = [evidence_value] if isinstance(evidence_value, str) else evidence_value if isinstance(evidence_value, list) else []
        scope = [str(item) for item in scope_items if isinstance(item, str)]
        evidence = [str(item) for item in evidence_items if isinstance(item, str)]
        serialized = json_safe_text(value)
        if not name or _SUSPICIOUS.search(serialized) or re.search(r"(?i)https?://|\b(?:curl|wget)\b|\|\s*(?:sh|bash)\b", serialized):
            dropped += 1
            warnings.append(f"Propuesta sospechosa o incompleta descartada: {name or 'sin nombre'}")
            continue
        valid_scope = [_matching_file(item, available_files) for item in scope]
        valid_scope = [item for item in valid_scope if item]
        if not valid_scope:
            dropped += 1
            warnings.append(f"Propuesta sin archivo de evidencia descartada: {name}")
            continue
        if not evidence or not any(_citation_matches(item, evidence) for item in valid_scope):
            dropped += 1
            warnings.append(f"Propuesta sin cita verificable descartada: {name}")
            continue
        confidence = _confidence(value.get("confidence", 0.5))
        accepted.append({
            "name": _slug(name),
            "purpose": str(value.get("purpose") or ""),
            "scope": valid_scope,
            "evidence": evidence,
            "change": str(value.get("change") or value.get("content") or ""),
            "plan": _as_strings(value.get("plan", [])),
            "category": str(value.get("category") or "maintainability"),
            "impact": str(value.get("impact") or "Impacto por validar"),
            "effort": str(value.get("effort") or "medium"),
            "confidence": confidence,
            "risk": str(value.get("risk") or "medium"),
            "verification": _as_strings(value.get("verification", [])),
            "notes": str(value.get("notes") or ""),
        })
    return accepted, dropped, warnings


def _matching_file(value: str, available_files: set[str]) -> str | None:
    normalized = value.replace("\\", "/").strip().strip("`./")
    normalized = re.sub(r":\d+(?::\d+)?$", "", normalized)
    if normalized in available_files:
        return normalized
    for candidate in available_files:
        if normalized.endswith("/" + candidate):
            return candidate
    return None


def _citation_matches(filename: str, evidence: list[str]) -> bool:
    return any(filename in item.replace("\\", "/") for item in evidence)


def _as_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _confidence(value: Any) -> float:
    if isinstance(value, str):
        labels = {"high": 0.85, "medium": 0.6, "low": 0.35}
        if value.strip().lower() in labels:
            return labels[value.strip().lower()]
    try:
        return max(0.0, min(1.0, float(value or 0.5)))
    except (TypeError, ValueError):
        return 0.5


def json_safe_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(f"{key} {json_safe_text(item)}" for key, item in value.items())
    if isinstance(value, list):
        return " ".join(json_safe_text(item) for item in value)
    return str(value)
