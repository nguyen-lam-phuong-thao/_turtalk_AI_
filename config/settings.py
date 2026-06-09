from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]
WINDOWS_ABSOLUTE_PATH_RE = re.compile(r"^[A-Za-z]:[\\/]")


def _normalize_env_value(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    normalized = value.strip()
    if not normalized:
        return None

    # Guard against accidental `:D:\path` values copied into .env.
    if len(normalized) >= 4 and normalized[0] == ":" and WINDOWS_ABSOLUTE_PATH_RE.match(normalized[1:]):
        normalized = normalized[1:]

    return normalized


def _get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = _normalize_env_value(os.getenv(name))
    if value is None:
        return default
    return value


def _get_bool(name: str, default: bool) -> bool:
    value = _get_env(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    value = _get_env(name)
    return int(value) if value is not None else default


def _get_float(name: str, default: float) -> float:
    value = _get_env(name)
    return float(value) if value is not None else default


def _decode_escaped_text(value: Optional[str], default: str) -> str:
    normalized = _normalize_env_value(value)
    if normalized is None:
        return default

    try:
        return bytes(normalized, "utf-8").decode("unicode_escape")
    except UnicodeDecodeError:
        return normalized


def _resolve_path(value: Optional[str], fallback: Path) -> Path:
    normalized = _normalize_env_value(value)
    if not normalized:
        return fallback

    if WINDOWS_ABSOLUTE_PATH_RE.match(normalized):
        if os.name == "nt":
            return Path(normalized)

        drive = normalized[0].lower()
        remainder = normalized[2:].replace("\\", "/").lstrip("/")
        return Path(f"/mnt/{drive}/{remainder}")

    path = Path(normalized)
    return path if path.is_absolute() else BASE_DIR / path


def _split_command(command: str) -> list[str]:
    normalized = _normalize_env_value(command)
    if normalized is None:
        return []

    if os.name == "nt":
        return shlex.split(normalized, posix=False)

    if WINDOWS_ABSOLUTE_PATH_RE.match(normalized):
        return [normalized]

    return shlex.split(normalized)


@dataclass(frozen=True)
class PathSettings:
    base_dir: Path
    prompt_path: Path
    output_dir: Path
    transcript_dir: Path
    llm_dir: Path
    audio_dir: Path
    debug_audio_dir: Path
    log_dir: Path
    eval_log_path: Path
    benchmark_report_path: Path


@dataclass(frozen=True)
class ASRSettings:
    sample_rate: int
    chunk_size_ms: int
    tail_padding_ms: int
    num_threads: int
    provider: str
    sherpa_provider: str
    decoding_method: str
    feature_dim: int
    whisper_model: str
    whisper_device: str
    whisper_compute_type: str
    tokens_path: Path
    encoder_path: Path
    decoder_path: Path
    joiner_path: Path

    @property
    def chunk_size_samples(self) -> int:
        return int(self.sample_rate * self.chunk_size_ms / 1000)

    @property
    def tail_padding_samples(self) -> int:
        return int(self.sample_rate * self.tail_padding_ms / 1000)


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    model: str
    api_key: str
    api_base: Optional[str]
    temperature: float
    max_tokens: int
    json_delimiter: str


@dataclass(frozen=True)
class TTSSettings:
    chunk_tokens: int
    piper_command: str
    piper_command_parts: list[str]
    voice_model: Path
    voice_config: Optional[Path]
    data_dir: Optional[Path]
    speaker: Optional[str]
    sentence_silence_sec: float
    timeout_sec: float
    playback_enabled: bool


@dataclass(frozen=True)
class RealtimeSettings:
    mic_device: Optional[str]
    max_record_sec: int
    block_size_ms: int

    @property
    def block_duration_sec(self) -> float:
        return self.block_size_ms / 1000.0


@dataclass(frozen=True)
class AppSettings:
    app_env: str
    log_level: str
    scenario_id: str
    debug_live_audio: bool
    paths: PathSettings
    asr: ASRSettings
    llm: LLMSettings
    tts: TTSSettings
    realtime: RealtimeSettings


def load_settings(env_file: Optional[Path] = None) -> AppSettings:
    load_dotenv(env_file or BASE_DIR / ".env", override=False)

    output_dir = _resolve_path(_get_env("OUTPUT_DIR"), BASE_DIR / "outputs")
    prompt_path = _resolve_path(
        _get_env("PROMPT_PATH"),
        BASE_DIR / "prompts" / "speaking_coach_prompt.md",
    )

    paths = PathSettings(
        base_dir=BASE_DIR,
        prompt_path=prompt_path,
        output_dir=output_dir,
        transcript_dir=output_dir / "transcripts",
        llm_dir=output_dir / "llm",
        audio_dir=output_dir / "audio",
        debug_audio_dir=output_dir / "debug_audio",
        log_dir=output_dir / "logs",
        eval_log_path=output_dir / "logs" / "eval_runs.jsonl",
        benchmark_report_path=output_dir / "benchmark_report.md",
    )

    asr_provider = _get_env("ASR_PROVIDER", "faster_whisper") or "faster_whisper"
    sherpa_provider = _get_env("ASR_SHERPA_PROVIDER")
    if sherpa_provider is None:
        sherpa_provider = asr_provider if asr_provider in {"cpu", "cuda", "coreml"} else "cpu"

    asr = ASRSettings(
        sample_rate=_get_int("ASR_SAMPLE_RATE", 16000),
        chunk_size_ms=_get_int("ASR_CHUNK_SIZE_MS", 320),
        tail_padding_ms=_get_int("ASR_TAIL_PADDING_MS", 640),
        num_threads=_get_int("ASR_NUM_THREADS", 2),
        provider=asr_provider,
        sherpa_provider=sherpa_provider,
        decoding_method=_get_env("ASR_DECODING_METHOD", "greedy_search")
        or "greedy_search",
        feature_dim=_get_int("ASR_FEATURE_DIM", 80),
        whisper_model=_get_env("ASR_WHISPER_MODEL", "small.en") or "small.en",
        whisper_device=_get_env("ASR_WHISPER_DEVICE", "cpu") or "cpu",
        whisper_compute_type=_get_env("ASR_WHISPER_COMPUTE_TYPE", "int8") or "int8",
        tokens_path=_resolve_path(_get_env("ASR_TOKENS_PATH"), BASE_DIR / "models" / "tokens.txt"),
        encoder_path=_resolve_path(_get_env("ASR_ENCODER_PATH"), BASE_DIR / "models" / "encoder.onnx"),
        decoder_path=_resolve_path(_get_env("ASR_DECODER_PATH"), BASE_DIR / "models" / "decoder.onnx"),
        joiner_path=_resolve_path(_get_env("ASR_JOINER_PATH"), BASE_DIR / "models" / "joiner.onnx"),
    )

    llm = LLMSettings(
        provider=_get_env("LLM_PROVIDER", "openai_compatible") or "openai_compatible",
        model=_get_env("LLM_MODEL", "gpt-4.1-mini") or "gpt-4.1-mini",
        api_key=_get_env("LLM_API_KEY", "") or "",
        api_base=_get_env("LLM_API_BASE"),
        temperature=_get_float("LLM_TEMPERATURE", 0.3),
        max_tokens=_get_int("LLM_MAX_TOKENS", 250),
        json_delimiter=_decode_escaped_text(_get_env("LLM_JSON_DELIMITER"), "\nJSON:"),
    )

    tts_command = _get_env("PIPER_COMMAND", "python3 -m piper") or "python3 -m piper"
    tts = TTSSettings(
        chunk_tokens=_get_int("TTS_CHUNK_TOKENS", 10),
        piper_command=tts_command,
        piper_command_parts=_split_command(tts_command),
        voice_model=_resolve_path(
            _get_env("PIPER_VOICE_MODEL"),
            BASE_DIR / "voices" / "voice.onnx",
        ),
        voice_config=_resolve_path(
            _get_env("PIPER_VOICE_CONFIG"),
            BASE_DIR / "voices" / "voice.onnx.json",
        )
        if _get_env("PIPER_VOICE_CONFIG")
        else None,
        data_dir=_resolve_path(_get_env("PIPER_DATA_DIR"), BASE_DIR / "voices")
        if _get_env("PIPER_DATA_DIR")
        else None,
        speaker=_get_env("PIPER_SPEAKER"),
        sentence_silence_sec=_get_float("PIPER_SENTENCE_SILENCE_SEC", 0.1),
        timeout_sec=_get_float("PIPER_TIMEOUT_SEC", 60.0),
        playback_enabled=_get_bool("PLAYBACK_ENABLED", False),
    )

    realtime = RealtimeSettings(
        mic_device=_get_env("MIC_DEVICE"),
        max_record_sec=_get_int("MIC_MAX_RECORD_SEC", 20),
        block_size_ms=_get_int("MIC_BLOCK_SIZE_MS", 320),
    )

    return AppSettings(
        app_env=_get_env("APP_ENV", "development") or "development",
        log_level=_get_env("LOG_LEVEL", "INFO") or "INFO",
        scenario_id=_get_env("SCENARIO_ID", "coffee_shop_drink") or "coffee_shop_drink",
        debug_live_audio=_get_bool("DEBUG_LIVE_AUDIO", True),
        paths=paths,
        asr=asr,
        llm=llm,
        tts=tts,
        realtime=realtime,
    )


def ensure_output_dirs(settings: AppSettings) -> None:
    for path in (
        settings.paths.output_dir,
        settings.paths.transcript_dir,
        settings.paths.llm_dir,
        settings.paths.audio_dir,
        settings.paths.debug_audio_dir,
        settings.paths.log_dir,
    ):
        path.mkdir(parents=True, exist_ok=True)
