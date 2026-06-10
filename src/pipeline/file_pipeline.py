from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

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
from src.utils.chunking import TextChunker
from src.utils.audio import get_wave_duration
from src.utils.latency import LatencyTracker


class FilePipeline:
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

    def run(
        self,
        audio_path: Path,
        scenario_id: str,
        reference_transcript: Optional[str] = None,
        debug_timestamp: Optional[str] = None,
        raw_audio_path: Optional[Path] = None,
        conversation_history: Optional[list[dict[str, str]]] = None,
    ) -> PipelineResult:
        run_id = uuid.uuid4().hex[:12]
        tracker = LatencyTracker()
        scenario = get_scenario(scenario_id)
        audio_stem = audio_path.stem
        transcript_output = self.settings.paths.transcript_dir / f"{audio_stem}.json"
        llm_output = self.settings.paths.llm_dir / f"{audio_stem}.json"
        converted_debug_path = (
            self.settings.paths.debug_audio_dir / f"live_converted_{debug_timestamp}.wav"
            if debug_timestamp
            else None
        )
        debug_json_path = (
            self.settings.paths.debug_audio_dir / f"live_asr_{debug_timestamp}.json"
            if debug_timestamp
            else None
        )
        asr_result = None
        llm_result = None

        try:
            asr_result = self.asr.transcribe_file(
                audio_path=audio_path,
                reference_transcript=reference_transcript,
                debug_converted_audio_path=converted_debug_path,
            )
            transcript_output.write_text(
                asr_result.model_dump_json(indent=2),
                encoding="utf-8",
            )
            self._write_live_debug_artifacts(
                debug_json_path=debug_json_path,
                raw_audio_path=raw_audio_path,
                converted_audio_path=converted_debug_path,
                transcript=asr_result.final_transcript,
                is_final=True,
            )

            text_chunker = TextChunker(max_tokens=self.settings.tts.chunk_tokens)
            chunk_results = []
            reply_index = self._next_reply_index()

            for event in self.llm.stream_coaching_reply(
                transcript=asr_result.final_transcript,
                scenario=scenario,
                conversation_history=conversation_history,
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

            llm_output.write_text(llm_result.model_dump_json(indent=2), encoding="utf-8")

            combined_audio_path = self.settings.paths.audio_dir / f"reply_{reply_index:03d}.wav"
            tts_result = self.tts.finalize(chunk_results, combined_audio_path)

            result = PipelineResult(
                run_id=run_id,
                mode="file",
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
            self._write_live_debug_artifacts(
                debug_json_path=debug_json_path,
                raw_audio_path=raw_audio_path,
                converted_audio_path=converted_debug_path,
                transcript=asr_result.final_transcript if asr_result else "",
                is_final=bool(asr_result),
            )
            self._record_failure(
                run_id=run_id,
                mode="file",
                scenario_id=scenario_id,
                audio_input=str(audio_path),
                reference_transcript=reference_transcript,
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

    def _write_live_debug_artifacts(
        self,
        debug_json_path: Optional[Path],
        raw_audio_path: Optional[Path],
        converted_audio_path: Optional[Path],
        transcript: str,
        is_final: bool,
    ) -> None:
        if debug_json_path is None:
            return

        duration_seconds = None
        if converted_audio_path is not None and converted_audio_path.exists():
            duration_seconds = get_wave_duration(converted_audio_path)

        payload = {
            "raw_audio_path": str(raw_audio_path) if raw_audio_path else None,
            "converted_audio_path": str(converted_audio_path) if converted_audio_path else None,
            "transcript": transcript,
            "is_final": is_final,
            "duration_seconds": duration_seconds,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        debug_json_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _record_failure(
        self,
        run_id: str,
        mode: str,
        scenario_id: str,
        audio_input: str,
        reference_transcript: Optional[str],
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
            reference_transcript=reference_transcript,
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
        pattern = "reply_*.wav"
        existing = sorted(self.settings.paths.audio_dir.glob(pattern))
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
