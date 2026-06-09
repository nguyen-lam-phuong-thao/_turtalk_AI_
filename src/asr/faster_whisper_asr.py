from __future__ import annotations

import logging
from typing import Iterable, Optional

import numpy as np

from config.settings import ASRSettings
from src.asr.base import PartialCallback, StreamingASR
from src.eval.metrics import word_error_rate
from src.schemas.outputs import ASRResult
from src.utils.audio import iter_audio_chunks, read_audio_file
from src.utils.latency import LatencyTracker


class FasterWhisperASR(StreamingASR):
    def __init__(self, settings: ASRSettings) -> None:
        self.settings = settings
        self.logger = logging.getLogger(self.__class__.__name__)
        self._model = None

    def transcribe_file(
        self,
        audio_path,
        reference_transcript: Optional[str] = None,
        on_partial: Optional[PartialCallback] = None,
        debug_converted_audio_path=None,
    ) -> ASRResult:
        samples, _ = read_audio_file(
            audio_path,
            self.settings.sample_rate,
            save_converted_to=debug_converted_audio_path,
        )
        return self._transcribe_samples(
            samples=samples,
            audio_input=str(audio_path),
            reference_transcript=reference_transcript,
            on_partial=on_partial,
        )

    def transcribe_audio_chunks(
        self,
        chunks: Iterable[np.ndarray],
        audio_input: str,
        reference_transcript: Optional[str] = None,
        on_partial: Optional[PartialCallback] = None,
    ) -> ASRResult:
        sample_list = [np.asarray(chunk, dtype=np.float32) for chunk in chunks]
        samples = (
            np.concatenate(sample_list)
            if sample_list
            else np.array([], dtype=np.float32)
        )
        return self._transcribe_samples(
            samples=samples,
            audio_input=audio_input,
            reference_transcript=reference_transcript,
            on_partial=on_partial,
        )

    def _transcribe_samples(
        self,
        samples: np.ndarray,
        audio_input: str,
        reference_transcript: Optional[str],
        on_partial: Optional[PartialCallback],
    ) -> ASRResult:
        model = self._get_model()
        tracker = LatencyTracker()
        language = "en" if self.settings.whisper_model.endswith(".en") else None
        segments, _ = model.transcribe(
            samples,
            language=language,
            condition_on_previous_text=False,
            vad_filter=False,
        )
        texts: list[str] = []
        segment_count = 0
        for segment in segments:
            segment_count += 1
            text = segment.text.strip()
            if text:
                texts.append(text)

        final_transcript = " ".join(texts).strip()
        if on_partial is not None and final_transcript:
            on_partial(final_transcript)

        wer = (
            word_error_rate(reference_transcript, final_transcript)
            if reference_transcript
            else None
        )

        return ASRResult(
            audio_input=audio_input,
            partial_transcripts=[],
            final_transcript=final_transcript,
            latency_sec=tracker.elapsed(),
            sample_rate=self.settings.sample_rate,
            chunk_count=segment_count,
            reference_transcript=reference_transcript,
            wer=wer,
        )

    def _get_model(self):  # type: ignore[no-untyped-def]
        if self._model is not None:
            return self._model

        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "faster-whisper is not installed. Install dependencies and configure the Whisper model settings."
            ) from exc

        self._model = WhisperModel(
            self.settings.whisper_model,
            device=self.settings.whisper_device,
            compute_type=self.settings.whisper_compute_type,
            cpu_threads=self.settings.num_threads,
        )
        return self._model
