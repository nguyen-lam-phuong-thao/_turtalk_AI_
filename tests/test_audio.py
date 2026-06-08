from pathlib import Path

import numpy as np

from src.utils.audio import read_audio_file, write_wave_file


def test_read_audio_file_accepts_wav_without_conversion(tmp_path: Path) -> None:
    input_path = tmp_path / "sample.wav"
    samples = np.zeros(1600, dtype=np.float32)
    write_wave_file(input_path, samples, 16000)

    loaded, sample_rate = read_audio_file(input_path, target_sample_rate=16000)

    assert sample_rate == 16000
    assert loaded.shape[0] == samples.shape[0]
