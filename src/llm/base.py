from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator

from config.scenarios import ScenarioDefinition
from src.schemas.outputs import LLMResult


@dataclass(frozen=True)
class LLMStreamChunk:
    text: str = ""
    is_final: bool = False
    result: LLMResult | None = None


class StreamingLLM(ABC):
    @abstractmethod
    def stream_coaching_reply(
        self,
        transcript: str,
        scenario: ScenarioDefinition,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> Iterator[LLMStreamChunk]:
        raise NotImplementedError
