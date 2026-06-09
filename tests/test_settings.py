from pathlib import Path

from config.settings import _split_command, load_settings


def test_split_command_preserves_windows_executable_path() -> None:
    command = r"D:\thao\d\model\piper_windows_amd64\piper\piper.exe"
    assert _split_command(command) == [command]


def test_load_settings_supports_faster_whisper_provider(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "ASR_PROVIDER=faster_whisper",
                "ASR_WHISPER_MODEL=small.en",
                "ASR_WHISPER_DEVICE=cpu",
                "ASR_WHISPER_COMPUTE_TYPE=int8",
            ]
        ),
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.asr.provider == "faster_whisper"
    assert settings.asr.whisper_model == "small.en"
    assert settings.asr.whisper_device == "cpu"
    assert settings.asr.whisper_compute_type == "int8"
