from __future__ import annotations

from datetime import datetime

import streamlit as st

from src.schemas.outputs import PipelineResult


def ensure_ui_state() -> None:
    st.session_state.setdefault("active_audio_source", None)
    st.session_state.setdefault("conversation_turns", [])
    st.session_state.setdefault("last_result", None)
    st.session_state.setdefault("last_conversation_run_id", None)
    st.session_state.setdefault("selected_scenario_id", None)


def clear_audio_inputs() -> None:
    st.session_state.pop("recorded_audio", None)
    st.session_state.pop("uploaded_audio", None)


def reset_demo_state(*, clear_audio: bool = True) -> None:
    st.session_state["conversation_turns"] = []
    st.session_state["last_result"] = None
    st.session_state["last_conversation_run_id"] = None
    st.session_state["active_audio_source"] = None
    if clear_audio:
        clear_audio_inputs()


def sync_scenario_state(scenario_id: str) -> None:
    selected_scenario_id = st.session_state.get("selected_scenario_id")
    if selected_scenario_id is None:
        st.session_state["selected_scenario_id"] = scenario_id
        return
    if selected_scenario_id == scenario_id:
        return

    reset_demo_state()
    st.session_state["selected_scenario_id"] = scenario_id


def set_active_audio_source(source: str) -> None:
    st.session_state["active_audio_source"] = source


def resolve_selected_audio(
    recorded_audio, uploaded_audio, preferred_source: str | None  # type: ignore[no-untyped-def]
) -> tuple[object | None, str | None]:
    if preferred_source == "upload" and uploaded_audio is not None:
        return uploaded_audio, "upload"
    if preferred_source == "record" and recorded_audio is not None:
        return recorded_audio, "record"

    if recorded_audio is not None and uploaded_audio is None:
        return recorded_audio, "record"
    if uploaded_audio is not None and recorded_audio is None:
        return uploaded_audio, "upload"
    if preferred_source == "upload" and recorded_audio is not None:
        return recorded_audio, "record"
    if preferred_source == "record" and uploaded_audio is not None:
        return uploaded_audio, "upload"
    if uploaded_audio is not None:
        return uploaded_audio, "upload"
    if recorded_audio is not None:
        return recorded_audio, "record"
    return None, None


def get_last_result() -> PipelineResult | None:
    payload = st.session_state.get("last_result")
    if payload is None:
        return None
    return PipelineResult.model_validate(payload)


def sync_conversation_from_result(result: PipelineResult | None) -> None:
    if result is None:
        return
    if st.session_state.get("last_conversation_run_id") == result.run_id:
        return

    timestamp = datetime.now().strftime("%H:%M")
    conversation_turns = st.session_state["conversation_turns"]
    conversation_turns.extend(
        [
            {
                "role": "user",
                "text": result.asr.final_transcript or "[empty transcript]",
                "timestamp": timestamp,
            },
            {
                "role": "assistant",
                "text": result.llm.structured_output.ai_reply,
                "timestamp": timestamp,
                "feedback": result.llm.structured_output.feedback,
                "audio_file": result.tts.combined_audio_file,
            },
        ]
    )
    st.session_state["last_conversation_run_id"] = result.run_id
