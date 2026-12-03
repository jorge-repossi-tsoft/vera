from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AIResult:
    mode: str = "static"
    provider: str = "none"
    requested: bool = False
    proposals: list[dict[str, Any]] = field(default_factory=list)
    dropped: int = 0
    warnings: list[str] = field(default_factory=list)
    usage: dict[str, int] = field(default_factory=dict)
    files_sent: list[str] = field(default_factory=list)
    dossier_tokens_estimate: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "provider": self.provider,
            "requested": self.requested,
            "proposals": len(self.proposals),
            "dropped": self.dropped,
            "warnings": list(self.warnings),
            "usage": dict(self.usage),
            "files_sent": list(self.files_sent),
            "dossier_tokens_estimate": self.dossier_tokens_estimate,
        }
