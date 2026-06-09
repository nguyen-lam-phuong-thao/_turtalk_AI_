from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

from config.settings import ASRSettings
from src.asr.base import PartialCallback, StreamingASR
from src.eval.metrics import word_error_rate
from src.schemas.outputs import ASRResult
from src.utils.audio import iter_audio_chunks, read_audio_file
from src.utils.latency import LatencyTracker


class ZipformerStreamingASR(StreamingASR):
    def __init__(self, settings: ASRSettings) -> None:
        self.settings = settings
        self.logger = logging.getLogger(self.__class__.__name__)

    def transcribe_file(
        self,
        audio_path: Path,
        reference_transcript: Optional[str] = None,
        on_partial: Optional[PartialCallback] = None,
        debug_converted_audio_path: Optional[Path] = None,
    ) -> ASRResult:
        samples, _ = read_audio_file(
            audio_path,
            self.settings.sample_rate,
            save_converted_to=debug_converted_audio_path,
        )
        chunks = iter_audio_chunks(samples, self.settings.chunk_size_samples)
        return self.transcribe_audio_chunks(
            chunks=chunks,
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
        recognizer = self._create_recognizer()
        stream = recognizer.create_stream()
        tracker = LatencyTracker()
        partials: list[str] = []
        chunk_count = 0

        for chunk in chunks:
            chunk_count += 1
            stream.accept_waveform(self.settings.sample_rate, chunk)
            self._drain_stream(recognizer, stream)
            partial = self._extract_text(recognizer.get_result(stream))
            if partial and (not partials or partial != partials[-1]):
                partials.append(partial)
                if on_partial is not None:
                    on_partial(partial)

        tail_padding = np.zeros(self.settings.tail_padding_samples, dtype=np.float32)
        stream.accept_waveform(self.settings.sample_rate, tail_padding)
        if hasattr(stream, "input_finished"):
            stream.input_finished()
        self._drain_stream(recognizer, stream)

        final_transcript = self._extract_text(recognizer.get_result(stream))
        wer = (
            word_error_rate(reference_transcript, final_transcript)
            if reference_transcript
            else None
        )

        return ASRResult(
            audio_input=audio_input,
            partial_transcripts=partials,
            final_transcript=final_transcript,
            latency_sec=tracker.elapsed(),
            sample_rate=self.settings.sample_rate,
            chunk_count=chunk_count,
            reference_transcript=reference_transcript,
            wer=wer,
        )

    def _create_recognizer(self):  # type: ignore[no-untyped-def]
        try:
            import sherpa_onnx
        except ImportError as exc:
            raise RuntimeError(
                "sherpa-onnx is not installed. Install dependencies and configure model paths."
            ) from exc

        missing = [
            path
            for path in (
                self.settings.tokens_path,
                self.settings.encoder_path,
                self.settings.decoder_path,
                self.settings.joiner_path,
            )
            if not path.is_file()
        ]
        if missing:
            raise FileNotFoundError(
                f"Missing ASR model files: {', '.join(str(path) for path in missing)}"
            )

        return sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=str(self.settings.tokens_path),
            encoder=str(self.settings.encoder_path),
            decoder=str(self.settings.decoder_path),
            joiner=str(self.settings.joiner_path),
            num_threads=self.settings.num_threads,
            sample_rate=self.settings.sample_rate,
            feature_dim=self.settings.feature_dim,
            decoding_method=self.settings.decoding_method,
            provider=self.settings.sherpa_provider,
        )

    def _drain_stream(self, recognizer, stream) -> None:  # type: ignore[no-untyped-def]
        while recognizer.is_ready(stream):
            if hasattr(recognizer, "decode_stream"):
                recognizer.decode_stream(stream)
            else:
                recognizer.decode_streams([stream])

    @staticmethod
    def _extract_text(result: object) -> str:
        if hasattr(result, "text"):
            text = getattr(result, "text")
            return str(text).strip()
        return str(result).strip()
