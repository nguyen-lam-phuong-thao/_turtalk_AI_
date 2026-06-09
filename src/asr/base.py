from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable, Iterable, Optional

import numpy as np

from src.schemas.outputs import ASRResult


PartialCallback = Callable[[str], None]


class StreamingASR(ABC):
    @abstractmethod
    def transcribe_file(
        self,
        audio_path: Path,
        reference_transcript: Optional[str] = None,
        on_partial: Optional[PartialCallback] = None,
        debug_converted_audio_path: Optional[Path] = None,
    ) -> ASRResult:
        raise NotImplementedError

    @abstractmethod
    def transcribe_audio_chunks(
        self,
        chunks: Iterable[np.ndarray],
        audio_input: str,
        reference_transcript: Optional[str] = None,
        on_partial: Optional[PartialCallback] = None,
    ) -> ASRResult:
        raise NotImplementedError
