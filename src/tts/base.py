from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.schemas.outputs import TTSChunkResult


class TextToSpeechEngine(ABC):
    @abstractmethod
    def synthesize_chunk(self, text: str, output_path: Path) -> TTSChunkResult:
        raise NotImplementedError
