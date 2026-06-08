from __future__ import annotations

from pathlib import Path

from config.settings import AppSettings, ensure_output_dirs, load_settings
from src.asr.zipformer_streaming_asr import ZipformerStreamingASR
from src.eval.eval_logger import EvaluationLogger
from src.llm.streaming_llm_client import StreamingLLMClient
from src.pipeline.file_pipeline import FilePipeline
from src.pipeline.realtime_pipeline import RealtimePipeline
from src.tts.piper_chunked_tts import PiperChunkedTTS
from src.utils.logger import setup_logging


def build_settings(env_file: Path | None = None) -> AppSettings:
    settings = load_settings(env_file=env_file)
    ensure_output_dirs(settings)
    setup_logging(settings.log_level, settings.paths.log_dir)
    return settings


def build_file_pipeline(settings: AppSettings) -> FilePipeline:
    asr = ZipformerStreamingASR(settings.asr)
    llm = StreamingLLMClient(settings.llm, settings.paths.prompt_path)
    tts = PiperChunkedTTS(settings.tts)
    eval_logger = EvaluationLogger(settings.paths.eval_log_path)
    return FilePipeline(settings, asr, llm, tts, eval_logger)


def build_realtime_pipeline(settings: AppSettings) -> RealtimePipeline:
    asr = ZipformerStreamingASR(settings.asr)
    llm = StreamingLLMClient(settings.llm, settings.paths.prompt_path)
    tts = PiperChunkedTTS(settings.tts)
    eval_logger = EvaluationLogger(settings.paths.eval_log_path)
    return RealtimePipeline(settings, asr, llm, tts, eval_logger)
