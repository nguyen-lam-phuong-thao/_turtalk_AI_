from ui.state import resolve_selected_audio


def test_resolve_selected_audio_prefers_record_when_record_is_latest() -> None:
    recorded = object()
    uploaded = object()

    selected_audio, selected_source = resolve_selected_audio(
        recorded_audio=recorded,
        uploaded_audio=uploaded,
        preferred_source="record",
    )

    assert selected_audio is recorded
    assert selected_source == "record"


def test_resolve_selected_audio_prefers_upload_when_upload_is_latest() -> None:
    recorded = object()
    uploaded = object()

    selected_audio, selected_source = resolve_selected_audio(
        recorded_audio=recorded,
        uploaded_audio=uploaded,
        preferred_source="upload",
    )

    assert selected_audio is uploaded
    assert selected_source == "upload"


def test_resolve_selected_audio_falls_back_when_preferred_source_is_empty() -> None:
    recorded = object()

    selected_audio, selected_source = resolve_selected_audio(
        recorded_audio=recorded,
        uploaded_audio=None,
        preferred_source="upload",
    )

    assert selected_audio is recorded
    assert selected_source == "record"


def test_resolve_selected_audio_returns_none_when_no_audio_exists() -> None:
    selected_audio, selected_source = resolve_selected_audio(
        recorded_audio=None,
        uploaded_audio=None,
        preferred_source=None,
    )

    assert selected_audio is None
    assert selected_source is None
