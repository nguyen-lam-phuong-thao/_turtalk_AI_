from __future__ import annotations

from pathlib import Path

import streamlit as st

from ui.components import (
    mascot_data_uri,
    persist_live_raw_debug_audio,
    persist_uploaded_audio,
    status_card,
)
from ui.layout import render_debug_paths
from ui.state import resolve_selected_audio, set_active_audio_source, sync_conversation_from_result


def render_practice_tab(  # type: ignore[no-untyped-def]
    pipeline,
    settings,
    scenario_id: str,
    scenario,
    reference_transcript: str,
) -> None:
    st.markdown(
        f"""
        <div class="practice-hero">
          <div>
            <div class="practice-kicker">Practice Mode</div>
            <h1>Let's practice speaking with Turtalk!</h1>
            <p>Speak in English, get helpful feedback, and build your confidence every day!</p>
          </div>
          <div class="practice-hero-art">
            <img src="{mascot_data_uri()}" alt="Turtalk turtle mascot" />
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chat_col, side_col = st.columns([1.55, 0.75], gap="large")

    with chat_col:
        render_conversation_area()
        recorded_audio, uploaded_audio = render_practice_input_area()
        selected_audio, selected_source = resolve_selected_audio(
            recorded_audio=recorded_audio,
            uploaded_audio=uploaded_audio,
            preferred_source=st.session_state.get("active_audio_source"),
        )
        render_active_source(selected_source)

        if st.button(
            "Run Speaking Coach",
            type="primary",
            use_container_width=True,
            disabled=selected_audio is None,
            key="practice_run_button",
        ):
            if selected_audio is None:
                st.warning("Record or upload an audio file first.")
            else:
                run_pipeline(
                    pipeline=pipeline,
                    settings=settings,
                    selected_audio=selected_audio,
                    selected_source=selected_source,
                    scenario_id=scenario_id,
                    reference_transcript=reference_transcript,
                )
                st.rerun()

    with side_col:
        render_practice_side_panel(scenario)


def render_practice_input_area():  # type: ignore[no-untyped-def]
    st.markdown(
        """
        <div class="practice-input-shell">
          <div class="practice-input-title">Tap to speak</div>
          <div class="practice-input-copy">Speak clearly and at a normal pace.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    record_tab, upload_tab = st.tabs(["Record", "Upload"])
    recorded_audio = None
    uploaded_audio = None

    with record_tab:
        recorded_audio = st.audio_input(
            "Tap to speak",
            sample_rate=16000,
            key="recorded_audio",
            on_change=set_active_audio_source,
            args=("record",),
        )
        if recorded_audio is not None:
            st.markdown('<div class="preview-label">Recorded preview</div>', unsafe_allow_html=True)
            st.audio(recorded_audio)

    with upload_tab:
        uploaded_audio = st.file_uploader(
            "Upload optional audio",
            type=["wav", "m4a"],
            accept_multiple_files=False,
            key="uploaded_audio",
            help="WAV or M4A is supported.",
            on_change=set_active_audio_source,
            args=("upload",),
        )
        if uploaded_audio is not None:
            st.markdown('<div class="preview-label">Uploaded preview</div>', unsafe_allow_html=True)
            st.audio(uploaded_audio)

    return recorded_audio, uploaded_audio


def run_pipeline(  # type: ignore[no-untyped-def]
    pipeline,
    settings,
    selected_audio,
    selected_source: str | None,
    scenario_id: str,
    reference_transcript: str,
) -> None:
    audio_path = persist_uploaded_audio(selected_audio)
    raw_debug_path = None
    debug_timestamp = None
    if settings.debug_live_audio and selected_source == "record":
        raw_debug_path, debug_timestamp = persist_live_raw_debug_audio(
            selected_audio,
            settings.paths.debug_audio_dir,
        )
    status_box = st.empty()
    status_box.markdown(
        status_card(
            "Turtalk is listening",
            [
                "Audio is saved and ready.",
                "ASR, scenario reply, and voice output are running.",
                "The new message will appear in the chat after processing.",
            ],
        ),
        unsafe_allow_html=True,
    )

    with st.spinner("Running ASR, LLM, and TTS..."):
        try:
            result = pipeline.run(
                audio_path=audio_path,
                scenario_id=scenario_id,
                reference_transcript=reference_transcript or None,
                debug_timestamp=debug_timestamp,
                raw_audio_path=raw_debug_path,
                conversation_history=st.session_state.get("conversation_turns", []),
            )
        except Exception as exc:
            status_box.empty()
            st.error(str(exc))
            render_debug_paths(
                settings.paths.log_dir / "app.log",
                settings.paths.eval_log_path,
            )
        else:
            status_box.empty()
            st.session_state["last_result"] = result.model_dump(mode="json")
            sync_conversation_from_result(result)


def render_conversation_area() -> None:
    st.markdown(
        """
        <div class="chat-shell">
          <div class="chat-shell-title">Conversation</div>
          <div class="chat-shell-copy">Your messages appear on the right. Turtalk replies on the left with text and voice.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    turns = st.session_state.get("conversation_turns", [])
    if not turns:
        st.markdown(
            f"""
            <div class="chat-empty-state">
              <img src="{mascot_data_uri()}" alt="Turtalk turtle mascot" />
              <div class="chat-empty-title">Start your first speaking turn</div>
              <div class="chat-empty-copy">Record your voice or upload a short audio clip, then run the speaking coach to begin the conversation.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    for turn in turns:
        role = turn["role"]
        timestamp = turn.get("timestamp", "")
        text = turn.get("text", "")

        if role == "user":
            st.markdown(
                f"""
                <div class="message-row user-row">
                  <div class="message-stack user-stack">
                    <div class="message-meta user-meta">You • {timestamp}</div>
                    <div class="message-bubble user-bubble">{text}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            continue

        st.markdown(
            f"""
            <div class="message-row assistant-row">
              <div class="assistant-avatar-wrap">
                <img class="assistant-avatar" src="{mascot_data_uri()}" alt="Turtalk mascot" />
              </div>
              <div class="message-stack assistant-stack">
                <div class="message-meta assistant-meta">Turtalk • {timestamp}</div>
                <div class="message-bubble assistant-bubble">
                  <div class="assistant-bubble-head">🔊 Voice reply ready</div>
                  <div>{text}</div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        audio_file = turn.get("audio_file")
        if audio_file:
            audio_path = Path(audio_file)
            if audio_path.exists():
                st.audio(audio_path.read_bytes(), format="audio/wav")

        feedback = turn.get("feedback")
        if feedback:
            st.markdown(
                f'<div class="practice-feedback-chip">Coach tip: {feedback}</div>',
                unsafe_allow_html=True,
            )


def render_practice_side_panel(scenario) -> None:  # type: ignore[no-untyped-def]
    turns = st.session_state.get("conversation_turns", [])
    completed_turns = len(turns) // 2

    st.markdown(
        f"""
        <div class="section-card practice-side-card">
          <div class="section-title">Conversation Tips</div>
          <div class="section-copy">Use short drink-ordering sentences. Try one idea at a time and speak clearly.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="section-card practice-side-card mint-card">
          <div class="section-title">Progress</div>
          <div class="progress-number">{completed_turns}</div>
          <div class="section-copy">completed speaking turn{'s' if completed_turns != 1 else ''}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="section-card practice-side-card yellow-card">
          <div class="section-title">Goal</div>
          <div class="section-copy">Finish the scenario: <strong>{scenario.title}</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_active_source(selected_source: str | None) -> None:
    if selected_source is None:
        return

    source_label = "Recorded audio" if selected_source == "record" else "Uploaded audio"
    st.markdown(
        f'<div class="active-source-banner">Current source: <strong>{source_label}</strong></div>',
        unsafe_allow_html=True,
    )
