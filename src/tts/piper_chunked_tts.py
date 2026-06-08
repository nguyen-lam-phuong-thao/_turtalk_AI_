from __future__ import annotations

import logging
import subprocess
import time
from pathlib import Path

from config.settings import TTSSettings
from src.schemas.outputs import TTSChunkResult, TTSResult
from src.tts.base import TextToSpeechEngine
from src.utils.audio import concat_wave_files, get_wave_duration, play_wave_file


class PiperChunkedTTS(TextToSpeechEngine):
    def __init__(self, settings: TTSSettings) -> None:
        self.settings = settings
        self.logger = logging.getLogger(self.__class__.__name__)

    def synthesize_chunk(self, text: str, output_path: Path) -> TTSChunkResult:
        if not self.settings.voice_model:
            raise RuntimeError("PIPER_VOICE_MODEL is missing")
        if not self.settings.voice_model.is_file():
            raise FileNotFoundError(
                f"Missing Piper voice model: {self.settings.voice_model}"
            )
        if self.settings.voice_config and not self.settings.voice_config.is_file():
            raise FileNotFoundError(
                f"Missing Piper voice config: {self.settings.voice_config}"
            )

        started_at = time.perf_counter()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            *self.settings.piper_command_parts,
            "-m",
            str(self.settings.voice_model),
        ]
        if self.settings.voice_config is not None:
            command.extend(["-c", str(self.settings.voice_config)])

        if self.settings.data_dir is not None:
            command.extend(["--data-dir", str(self.settings.data_dir)])
        if self.settings.speaker:
            command.extend(["--speaker", self.settings.speaker])

        command.extend(
            [
                "-f",
                str(output_path),
                "--sentence-silence",
                str(self.settings.sentence_silence_sec),
            ]
        )

        text_input = text.strip()
        if not text_input:
            raise RuntimeError("Cannot synthesize an empty TTS chunk")

        self.logger.info(
            "Starting Piper chunk synthesis -> %s | text=%r",
            output_path,
            _truncate_text(text_input),
        )

        try:
            subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                input=text_input + "\n",
                timeout=self.settings.timeout_sec,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "Piper command was not found. Check PIPER_COMMAND in .env."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"Piper synthesis timed out after {self.settings.timeout_sec:.1f}s "
                f"for chunk {output_path.name}"
            ) from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"Piper synthesis failed: {exc.stderr.strip() or exc.stdout.strip()}"
            ) from exc

        latency = time.perf_counter() - started_at
        duration = get_wave_duration(output_path)
        self.logger.info("Synthesized TTS chunk in %.3fs -> %s", latency, output_path)

        return TTSChunkResult(
            text=text,
            file_path=str(output_path),
            duration_sec=duration,
            latency_sec=latency,
        )

    def finalize(
        self,
        chunks: list[TTSChunkResult],
        combined_output_path: Path,
    ) -> TTSResult:
        combined_output_path.parent.mkdir(parents=True, exist_ok=True)
        chunk_paths = [Path(chunk.file_path) for chunk in chunks]
        started_at = time.perf_counter()
        concat_wave_files(chunk_paths, combined_output_path)
        latency = time.perf_counter() - started_at

        if self.settings.playback_enabled:
            play_wave_file(combined_output_path)

        return TTSResult(
            model=str(self.settings.voice_model),
            chunk_count=len(chunks),
            audio_files=[str(path) for path in chunk_paths],
            latency_sec=latency + sum(chunk.latency_sec for chunk in chunks),
            combined_audio_file=str(combined_output_path),
        )


def _truncate_text(text: str, limit: int = 80) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."
