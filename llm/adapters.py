from __future__ import annotations

from typing import Any


def proposal_dict(proposal: dict[str, Any], index: int) -> dict[str, Any]:
    scope = proposal.get("scope", [])
    source = scope[0] if scope else ""
    line = _line(proposal.get("evidence", []), source)
    change = proposal.get("change") or "Revisar el hallazgo con el contexto del proyecto."
    plan = proposal.get("plan") or [change]
    return {
        "improvement_id": f"IMP-LLM-{index:04d}",
        "name": proposal.get("name") or f"vera-improvement-{index}",
        "title": proposal.get("purpose") or proposal.get("name") or "Mejora propuesta por IA",
        "category": proposal.get("category", "maintainability"),
        "priority": proposal.get("impact", "medium"),
        "status": "proposed",
        "evidence": proposal.get("evidence", []),
        "expected_benefit": proposal.get("impact", "Impacto por validar"),
        "change": change,
        "plan": " ".join(plan),
        "recommendation": change,
        "risk": proposal.get("risk", "medium"),
        "effort": proposal.get("effort", "medium"),
        "verification": proposal.get("verification", []),
        "description": proposal.get("purpose", "Propuesta interpretada a partir de evidencia del proyecto."),
        "impact": proposal.get("impact", "Impacto por validar"),
        "source_file": source,
        "source_line": line,
        "source": "llm",
        "confidence": proposal.get("confidence", 0.5),
        "scope": scope,
        "review": None,
        "notes": proposal.get("notes", "La IA propone; la persona debe revisar y aplicar.")
    }


def apply_reviews(proposals: list[dict[str, Any]], reviews: list[dict[str, Any]]) -> None:
    by_name = {str(item.get("name")): item for item in reviews if isinstance(item, dict)}
    for proposal in proposals:
        review = by_name.get(str(proposal.get("name"))) or by_name.get(str(proposal.get("title")))
        if not review:
            continue
        confidence = max(0.0, min(1.0, float(review.get("confidence", proposal.get("confidence", 0.5)) or 0.0)))
        proposal["review"] = {"verdict": review.get("verdict", "review"), "confidence": confidence, "reason": str(review.get("reason", ""))}
        proposal["confidence"] = min(float(proposal.get("confidence", 0.5)), confidence)
        if review.get("verdict") == "reject":
            proposal["status"] = "rejected"


def _line(evidence: list[str], source: str) -> int | None:
    for item in evidence:
        if source and source in item:
            tail = item.split(source, 1)[1].lstrip(":# ")
            digits = "".join(character for character in tail.split()[0] if character.isdigit()) if tail.split() else ""
            if digits:
                return int(digits)
    return None
