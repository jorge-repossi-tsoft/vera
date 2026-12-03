from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0


@dataclass
class TokenBudget:
    daily_tokens: int = 250000
    max_calls: int = 2
    max_input_tokens: int = 100000
    usage: Usage = field(default_factory=Usage)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def reserve(self, input_tokens: int) -> None:
        with self._lock:
            if self.usage.calls >= self.max_calls:
                raise BudgetExceeded("Se alcanzo el maximo de llamadas IA por analisis")
            if self.usage.input_tokens + input_tokens > self.max_input_tokens:
                raise BudgetExceeded("Se alcanzo el maximo de tokens de entrada por analisis")
            if self.usage.input_tokens + input_tokens + self.usage.cache_read_tokens > self.daily_tokens:
                raise BudgetExceeded("Se alcanzo el limite diario de tokens IA")
            self.usage.calls += 1
            self.usage.input_tokens += input_tokens

    def response(self, output_tokens: int, cache_read_tokens: int = 0) -> None:
        with self._lock:
            self.usage.output_tokens += output_tokens
            self.usage.cache_read_tokens += cache_read_tokens


def budget_from_env() -> TokenBudget:
    def integer(name: str, default: int) -> int:
        try:
            return max(1, int(os.getenv(name, str(default))))
        except ValueError:
            return default
    return TokenBudget(daily_tokens=integer("VERA_LLM_DAILY_TOKENS", 250000), max_calls=integer("VERA_LLM_MAX_CALLS", 2), max_input_tokens=integer("VERA_LLM_MAX_INPUT_TOKENS", 100000))
