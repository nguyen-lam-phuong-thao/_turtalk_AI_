from __future__ import annotations

import logging
import queue
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

from config.scenarios import get_scenario
from config.settings import AppSettings
from src.asr.base import StreamingASR
from src.eval.eval_logger import EvaluationLogger
from src.eval.report_writer import write_benchmark_report
from src.llm.base import StreamingLLM
from src.schemas.outputs import (
    ASREvalSummary,
    EvalRunRecord,
    LLMEvalSummary,
    PipelineResult,
    TTSEvalSummary,
)
from src.tts.piper_chunked_tts import PiperChunkedTTS
from src.utils.audio import write_wave_file
from src.utils.chunking import TextChunker
from src.utils.latency import LatencyTracker


class RealtimePipeline:
    def __init__(
        self,
        settings: AppSettings,
        asr: StreamingASR,
        llm: StreamingLLM,
        tts: PiperChunkedTTS,
        eval_logger: EvaluationLogger,
    ) -> None:
        self.settings = settings
        self.asr = asr
        self.llm = llm
        self.tts = tts
        self.eval_logger = eval_logger
        self.logger = logging.getLogger(self.__class__.__name__)

    def run(self, scenario_id: str) -> PipelineResult:
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError("sounddevice is required for realtime mode") from exc

        scenario = get_scenario(scenario_id)
        tracker = LatencyTracker()
        run_id = uuid.uuid4().hex[:12]
        audio_queue: queue.Queue[np.ndarray | None] = queue.Queue()
        collected_samples: list[np.ndarray] = []
        block_size = int(
            self.settings.asr.sample_rate
            * self.settings.realtime.block_duration_sec
        )

        def audio_callback(indata, frames, time_info, status) -> None:  # type: ignore[no-untyped-def]
            if status:
                self.logger.warning("Microphone status: %s", status)
            mono = np.asarray(indata[:, 0], dtype=np.float32).copy()
            audio_queue.put(mono)

        asr_result = None
        llm_result = None
        temp_input = self.settings.paths.audio_dir / f"realtime_input_{run_id}.wav"

        try:
            with sd.InputStream(
                samplerate=self.settings.asr.sample_rate,
                channels=1,
                blocksize=block_size,
                device=self.settings.realtime.mic_device,
                callback=audio_callback,
                dtype="float32",
            ):
                self.logger.info(
                    "Recording from microphone for up to %ss",
                    self.settings.realtime.max_record_sec,
                )
                for _ in range(
                    int(
                        self.settings.realtime.max_record_sec
                        / self.settings.realtime.block_duration_sec
                    )
                ):
                    collected_samples.append(audio_queue.get())

            samples = (
                np.concatenate(collected_samples)
                if collected_samples
                else np.array([], dtype=np.float32)
            )
            write_wave_file(temp_input, samples, self.settings.asr.sample_rate)

            asr_result = self.asr.transcribe_audio_chunks(
                chunks=collected_samples,
                audio_input=str(temp_input),
            )

            text_chunker = TextChunker(max_tokens=self.settings.tts.chunk_tokens)
            chunk_results = []
            reply_index = self._next_reply_index()

            for event in self.llm.stream_coaching_reply(
                transcript=asr_result.final_transcript,
                scenario=scenario,
                conversation_history=None,
            ):
                if event.is_final:
                    llm_result = event.result
                    continue

                for text_chunk in text_chunker.push(event.text):
                    chunk_path = (
                        self.settings.paths.audio_dir
                        / f"reply_{reply_index:03d}_chunk_{len(chunk_results) + 1:03d}.wav"
                    )
                    chunk_results.append(self.tts.synthesize_chunk(text_chunk, chunk_path))

            remainder = text_chunker.flush()
            if remainder:
                chunk_path = (
                    self.settings.paths.audio_dir
                    / f"reply_{reply_index:03d}_chunk_{len(chunk_results) + 1:03d}.wav"
                )
                chunk_results.append(self.tts.synthesize_chunk(remainder, chunk_path))

            if llm_result is None:
                raise RuntimeError("LLM streaming finished without a final result")

            if not chunk_results:
                chunk_path = (
                    self.settings.paths.audio_dir / f"reply_{reply_index:03d}_chunk_001.wav"
                )
                chunk_results.append(
                    self.tts.synthesize_chunk(
                        llm_result.structured_output.ai_reply,
                        chunk_path,
                    )
                )

            combined_audio_path = self.settings.paths.audio_dir / f"reply_{reply_index:03d}.wav"
            tts_result = self.tts.finalize(chunk_results, combined_audio_path)

            result = PipelineResult(
                run_id=run_id,
                mode="realtime",
                scenario_id=scenario_id,
                asr=asr_result,
                llm=llm_result,
                tts=tts_result,
                total_latency_sec=tracker.elapsed(),
                status="success",
            )
            self._record_eval(result)
            return result
        except Exception as exc:
            self._record_failure(
                run_id=run_id,
                mode="realtime",
                scenario_id=scenario_id,
                audio_input=str(temp_input),
                total_latency_sec=tracker.elapsed(),
                error=str(exc),
                asr_result=asr_result,
                llm_result=llm_result,
            )
            raise

    def _record_eval(self, result: PipelineResult) -> None:
        record = EvalRunRecord(
            run_id=result.run_id,
            timestamp=datetime.now(timezone.utc),
            mode=result.mode,
            scenario_id=result.scenario_id,
            audio_input=result.asr.audio_input,
            reference_transcript=result.asr.reference_transcript,
            asr=ASREvalSummary(
                final_transcript=result.asr.final_transcript,
                partial_transcripts=result.asr.partial_transcripts,
                wer=result.asr.wer,
                latency_sec=result.asr.latency_sec,
            ),
            llm=LLMEvalSummary(
                provider=result.llm.provider,
                model=result.llm.model,
                first_token_sec=result.llm.first_token_sec,
                full_response_sec=result.llm.full_response_sec,
                json_valid=result.llm.json_valid,
                ai_reply=result.llm.structured_output.ai_reply,
                detected_entities=result.llm.structured_output.detected_entities,
                feedback=result.llm.structured_output.feedback,
            ),
            tts=TTSEvalSummary(
                model=result.tts.model,
                chunk_count=result.tts.chunk_count,
                audio_files=[*result.tts.audio_files, result.tts.combined_audio_file],
                latency_sec=result.tts.latency_sec,
            ),
            total_latency_sec=result.total_latency_sec,
            status=result.status,
            error=result.error,
        )
        self.eval_logger.append(record)
        records = self.eval_logger.read_all()
        write_benchmark_report(self.settings.paths.benchmark_report_path, records)

    def _record_failure(
        self,
        run_id: str,
        mode: str,
        scenario_id: str,
        audio_input: str,
        total_latency_sec: float,
        error: str,
        asr_result,
        llm_result,
    ) -> None:
        record = EvalRunRecord(
            run_id=run_id,
            timestamp=datetime.now(timezone.utc),
            mode=mode,
            scenario_id=scenario_id,
            audio_input=audio_input,
            reference_transcript=None,
            asr=ASREvalSummary(
                final_transcript=asr_result.final_transcript if asr_result else "",
                partial_transcripts=asr_result.partial_transcripts if asr_result else [],
                wer=asr_result.wer if asr_result else None,
                latency_sec=asr_result.latency_sec if asr_result else 0.0,
            ),
            llm=LLMEvalSummary(
                provider=llm_result.provider if llm_result else self.settings.llm.provider,
                model=llm_result.model if llm_result else self.settings.llm.model,
                first_token_sec=llm_result.first_token_sec if llm_result else 0.0,
                full_response_sec=llm_result.full_response_sec if llm_result else 0.0,
                json_valid=llm_result.json_valid if llm_result else False,
                ai_reply=(
                    llm_result.structured_output.ai_reply if llm_result else ""
                ),
                detected_entities=(
                    llm_result.structured_output.detected_entities if llm_result else []
                ),
                feedback=llm_result.structured_output.feedback if llm_result else "",
            ),
            tts=TTSEvalSummary(
                model=str(self.settings.tts.voice_model) if self.settings.tts.voice_model else "unknown",
                chunk_count=0,
                audio_files=[],
                latency_sec=0.0,
            ),
            total_latency_sec=total_latency_sec,
            status="failed",
            error=error,
        )
        self.eval_logger.append(record)
        records = self.eval_logger.read_all()
        write_benchmark_report(self.settings.paths.benchmark_report_path, records)

    def _next_reply_index(self) -> int:
        existing = sorted(self.settings.paths.audio_dir.glob("reply_*.wav"))
        indexes = []
        for path in existing:
            stem = path.stem
            if "_chunk_" in stem:
                continue
            try:
                indexes.append(int(stem.split("_")[-1]))
            except ValueError:
                continue
        return (max(indexes) + 1) if indexes else 1
