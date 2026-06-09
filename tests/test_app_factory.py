from src.app_factory import build_asr, build_settings
from src.asr.faster_whisper_asr import FasterWhisperASR
from src.asr.zipformer_streaming_asr import ZipformerStreamingASR


def test_build_asr_uses_faster_whisper_when_configured(tmp_path, monkeypatch) -> None:
    for name in (
        "ASR_PROVIDER",
        "ASR_WHISPER_MODEL",
        "ASR_WHISPER_DEVICE",
        "ASR_WHISPER_COMPUTE_TYPE",
        "ASR_SHERPA_PROVIDER",
    ):
        monkeypatch.delenv(name, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("ASR_PROVIDER=faster_whisper\n", encoding="utf-8")

    settings = build_settings(env_file=env_file)

    asr = build_asr(settings)
    assert isinstance(asr, FasterWhisperASR)


def test_build_asr_keeps_zipformer_as_fallback(tmp_path, monkeypatch) -> None:
    for name in (
        "ASR_PROVIDER",
        "ASR_WHISPER_MODEL",
        "ASR_WHISPER_DEVICE",
        "ASR_WHISPER_COMPUTE_TYPE",
        "ASR_SHERPA_PROVIDER",
    ):
        monkeypatch.delenv(name, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("ASR_PROVIDER=cpu\n", encoding="utf-8")

    settings = build_settings(env_file=env_file)

    asr = build_asr(settings)
    assert isinstance(asr, ZipformerStreamingASR)
