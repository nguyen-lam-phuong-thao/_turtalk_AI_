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
from ui.state import (
    clear_audio_inputs,
    reset_demo_state,
    resolve_selected_audio,
    set_active_audio_source,
    sync_conversation_from_result,
)


MAX_DEMO_TURNS = 2


def get_completed_turns() -> int:
    return len(st.session_state.get("conversation_turns", [])) // 2


def is_demo_complete() -> bool:
    return get_completed_turns() >= MAX_DEMO_TURNS


def render_practice_tab(  # type: ignore[no-untyped-def]
    pipeline,
    settings,
    scenario_id: str,
    scenario,
    reference_transcript: str,
) -> None:
    st.markdown(
        f"""
        <div class="section-card page-intro-card">
          <div class="section-title">Practice speaking</div>
          <div class="section-copy">
            Record or upload one short answer. Turtalk will run ASR, LLM, TTS, and feedback for
            <strong>{scenario.title}</strong>.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chat_col, side_col = st.columns([1.55, 0.75], gap="large")

    with chat_col:
        render_conversation_area()

        completed_turns = get_completed_turns()
        turn_limit_reached = completed_turns >= MAX_DEMO_TURNS

        recorded_audio, uploaded_audio = render_practice_input_area(
            disabled=turn_limit_reached,
        )
        selected_audio, selected_source = resolve_selected_audio(
            recorded_audio=recorded_audio,
            uploaded_audio=uploaded_audio,
            preferred_source=st.session_state.get("active_audio_source"),
        )

        render_active_source(selected_source)

        if turn_limit_reached:
            st.success(
                f"Practice complete. The demo stops after {MAX_DEMO_TURNS} speaking turns.",
            )
        elif completed_turns > 0:
            remaining_turns = MAX_DEMO_TURNS - completed_turns
            st.info(f"{remaining_turns} speaking turn remaining.")

        run_clicked = st.button(
            "Run Speaking Coach",
            type="primary",
            use_container_width=True,
            disabled=selected_audio is None or turn_limit_reached,
            key="practice_run_button",
        )

        if run_clicked:
            if selected_audio is None:
                st.warning("Record or upload an audio file first.")
            elif turn_limit_reached:
                st.warning("This demo is already complete. Reset it to start again.")
            else:
                did_run = run_pipeline(
                    pipeline=pipeline,
                    settings=settings,
                    selected_audio=selected_audio,
                    selected_source=selected_source,
                    scenario_id=scenario_id,
                    reference_transcript=reference_transcript,
                )
                if did_run:
                    st.rerun()

        if st.button(
            "Reset demo conversation",
            use_container_width=True,
            key="practice_reset_button",
        ):
            reset_demo_state()
            st.rerun()

    with side_col:
        render_practice_side_panel(scenario)


def render_practice_input_area(disabled: bool = False):  # type: ignore[no-untyped-def]
    st.markdown(
        """
        <div class="practice-input-shell">
          <div class="practice-input-title">Voice input</div>
          <div class="practice-input-copy">Use record for live practice, or upload an existing audio sample.</div>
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
            disabled=disabled,
        )
        if recorded_audio is not None:
            st.markdown(
                '<div class="preview-label">Recorded preview</div>',
                unsafe_allow_html=True,
            )
            st.audio(recorded_audio)

    with upload_tab:
        uploaded_audio = st.file_uploader(
            "Upload audio",
            type=["wav", "m4a"],
            accept_multiple_files=False,
            key="uploaded_audio",
            help="WAV or M4A is supported.",
            on_change=set_active_audio_source,
            args=("upload",),
            disabled=disabled,
        )
        if uploaded_audio is not None:
            st.markdown(
                '<div class="preview-label">Uploaded preview</div>',
                unsafe_allow_html=True,
            )
            st.audio(uploaded_audio)

    return recorded_audio, uploaded_audio


def run_pipeline(  # type: ignore[no-untyped-def]
    pipeline,
    settings,
    selected_audio,
    selected_source: str | None,
    scenario_id: str,
    reference_transcript: str,
) -> bool:
    if selected_audio is None:
        st.warning("Record or upload an audio file first.")
        return False

    if is_demo_complete():
        st.warning("This demo is already complete. Reset it to start again.")
        return False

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
            "Running AI pipeline",
            [
                "Audio saved.",
                "ASR, LLM, and TTS are running.",
                "Results will appear in the conversation, Results tab, and AI Trace tab.",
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
            return False

    status_box.empty()
    st.session_state["last_result"] = result.model_dump(mode="json")
    sync_conversation_from_result(result)
    clear_audio_inputs()
    st.session_state["active_audio_source"] = None
    return True


def render_conversation_area() -> None:
    st.markdown(
        """
        <div class="chat-shell">
          <div class="chat-shell-title">Conversation</div>
          <div class="chat-shell-copy">The latest student transcript and Turtalk reply are shown here.</div>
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
              <div class="chat-empty-copy">Record your voice or upload a short audio clip, then run the coach.</div>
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
                  <div class="assistant-bubble-head">Voice reply ready</div>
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
    completed_turns = get_completed_turns()
    status_text = "Complete" if completed_turns >= MAX_DEMO_TURNS else "In progress"

    st.markdown(
        f"""
        <div class="section-card practice-side-card">
          <div class="section-title">Run setup</div>
          <div class="snapshot-item"><span>📚</span><strong>Scenario:</strong> {scenario.title}</div>
          <div class="snapshot-item"><span>🎯</span><strong>Goal:</strong> Speak one clear answer at a time.</div>
          <div class="snapshot-item"><span>🔁</span><strong>Turns:</strong> {completed_turns}/{MAX_DEMO_TURNS}</div>
          <div class="snapshot-item"><span>🏁</span><strong>Status:</strong> {status_text}</div>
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