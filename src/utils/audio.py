from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Iterable

import numpy as np


def read_wave_file(path: Path, target_sample_rate: int) -> tuple[np.ndarray, int]:
    with contextlib.closing(wave.open(str(path), "rb")) as wav_file:
        channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
        frame_count = wav_file.getnframes()
        raw_frames = wav_file.readframes(frame_count)

    dtype_map = {1: np.int8, 2: np.int16, 4: np.int32}
    if sample_width not in dtype_map:
        raise ValueError(f"Unsupported sample width: {sample_width}")

    audio = np.frombuffer(raw_frames, dtype=dtype_map[sample_width]).astype(np.float32)
    if channels > 1:
        audio = audio.reshape(-1, channels).mean(axis=1)

    scale = float(np.iinfo(dtype_map[sample_width]).max)
    audio = audio / scale

    if sample_rate != target_sample_rate:
        audio = resample_audio(audio, sample_rate, target_sample_rate)
        sample_rate = target_sample_rate

    return audio.astype(np.float32), sample_rate


def read_audio_file(
    path: Path,
    target_sample_rate: int,
    save_converted_to: Path | None = None,
) -> tuple[np.ndarray, int]:
    if path.suffix.lower() == ".wav":
        audio, sample_rate = read_wave_file(path, target_sample_rate)
    else:
        temp_wav_path = convert_audio_to_wav(path)
        try:
            audio, sample_rate = read_wave_file(temp_wav_path, target_sample_rate)
        finally:
            with contextlib.suppress(FileNotFoundError):
                temp_wav_path.unlink()

    if save_converted_to is not None:
        write_wave_file(save_converted_to, audio, target_sample_rate)

    return audio, sample_rate


def convert_audio_to_wav(path: Path) -> Path:
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        raise RuntimeError(
            "Non-WAV input requires ffmpeg. Install ffmpeg or convert the file to .wav first."
        )

    with tempfile.NamedTemporaryFile(
        suffix=".wav",
        prefix="turtalk_input_",
        delete=False,
    ) as temp_file:
        temp_wav_path = Path(temp_file.name)

    command = [
        ffmpeg_path,
        "-y",
        "-i",
        str(path),
        "-ac",
        "1",
        "-ar",
        "16000",
        str(temp_wav_path),
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        with contextlib.suppress(FileNotFoundError):
            temp_wav_path.unlink()
        raise RuntimeError(
            f"ffmpeg failed to convert {path.name}: {exc.stderr.strip() or exc.stdout.strip()}"
        ) from exc

    if not temp_wav_path.exists() or os.path.getsize(temp_wav_path) == 0:
        raise RuntimeError(f"ffmpeg did not produce a valid WAV file for {path.name}")

    return temp_wav_path


def resample_audio(
    samples: np.ndarray, original_rate: int, target_rate: int
) -> np.ndarray:
    if original_rate == target_rate:
        return samples
    duration = len(samples) / original_rate
    source_positions = np.linspace(0.0, duration, num=len(samples), endpoint=False)
    target_length = int(round(duration * target_rate))
    target_positions = np.linspace(0.0, duration, num=target_length, endpoint=False)
    return np.interp(target_positions, source_positions, samples).astype(np.float32)


def iter_audio_chunks(samples: np.ndarray, chunk_size: int) -> Iterable[np.ndarray]:
    for start in range(0, len(samples), chunk_size):
        yield samples[start : start + chunk_size].astype(np.float32)


def write_wave_file(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype(np.int16)

    with contextlib.closing(wave.open(str(path), "wb")) as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm16.tobytes())


def get_wave_duration(path: Path) -> float:
    with contextlib.closing(wave.open(str(path), "rb")) as wav_file:
        return wav_file.getnframes() / float(wav_file.getframerate())


def concat_wave_files(input_paths: list[Path], output_path: Path) -> None:
    if not input_paths:
        raise ValueError("No input WAV files provided")

    merged: list[np.ndarray] = []
    target_rate: int | None = None

    for input_path in input_paths:
        audio, sample_rate = read_wave_file(input_path, target_sample_rate=16000)
        if target_rate is None:
            target_rate = sample_rate
        merged.append(audio)

    write_wave_file(output_path, np.concatenate(merged), target_rate or 16000)


def play_wave_file(path: Path) -> None:
    try:
        import sounddevice as sd
    except ImportError as exc:
        raise RuntimeError("sounddevice is required for playback") from exc

    audio, sample_rate = read_wave_file(path, target_sample_rate=16000)
    sd.play(audio, sample_rate)
    sd.wait()
