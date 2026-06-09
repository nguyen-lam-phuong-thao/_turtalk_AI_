from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.schemas.outputs import PipelineResult
from ui.components import artifact_paths, content_card, entity_chips, mascot_data_uri


def render_dashboard_tab(settings, scenario, result: PipelineResult | None) -> None:  # type: ignore[no-untyped-def]
    st.markdown(
        f"""
        <div class="dashboard-hero">
          <div class="dashboard-copy">
            <div class="dashboard-kicker">Coach Dashboard</div>
            <h2>Turtalk AI Speaking Coach</h2>
            <p>Monitor the latest speaking attempt, review the transcript, and inspect the generated reply.</p>
          </div>
          <div class="dashboard-hero-art">
            <div class="speech-bubble">You can do it!</div>
            <img src="{mascot_data_uri()}" alt="Turtalk turtle mascot" />
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([0.95, 1.05], gap="large")

    with left_col:
        render_dashboard_student_input_card()
        render_setup_snapshot_card(settings)
        render_expected_output_card()
        render_scenario_notes_card(scenario)
        render_latest_structured_output(result)

    with right_col:
        if result is None:
            st.markdown(
                """
                <div class="section-card empty-dashboard-card">
                  <div class="section-title">No run yet</div>
                  <div class="section-copy">Open the Practice tab, record or upload audio, and run the speaking coach to fill this dashboard.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            render_result(result, settings)


def render_dashboard_student_input_card() -> None:
    active_source = st.session_state.get("active_audio_source")
    source_label = (
        "Recorded audio"
        if active_source == "record"
        else "Uploaded audio"
        if active_source == "upload"
        else "No source selected yet"
    )
    st.markdown(
        f"""
        <div class="section-card student-card">
          <div class="section-title-row">
            <div class="section-title">🎤 Student Input</div>
            <div class="section-pill">Practice tab controls this</div>
          </div>
          <div class="student-subtitle">Current source: {source_label}</div>
          <div class="wave-card">
            <div class="wave-bar bar-a"></div>
            <div class="wave-bar bar-b"></div>
            <div class="wave-bar bar-c"></div>
            <div class="wave-bar bar-d"></div>
            <div class="wave-text">Example: “I'd like a cappuccino, please.”</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_setup_snapshot_card(settings) -> None:  # type: ignore[no-untyped-def]
    st.markdown(
        f"""
        <div class="section-card snapshot-card">
          <div class="section-title">⚙️ Setup Snapshot</div>
          <div class="snapshot-item"><span>☕</span><strong>Scenario:</strong> {settings.scenario_id}</div>
          <div class="snapshot-item"><span>🎧</span><strong>ASR sample rate:</strong> {settings.asr.sample_rate}</div>
          <div class="snapshot-item"><span>🗣️</span><strong>TTS chunk token target:</strong> {settings.tts.chunk_tokens}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_expected_output_card() -> None:
    st.markdown(
        f"""
        <div class="section-card output-card">
          <div class="output-card-row">
            <img src="{mascot_data_uri()}" alt="Mascot" />
            <div>
              <div class="section-title">🌼 Expected Output</div>
              <div class="output-copy">
                The UI should show the student's transcript, the coach reply text, and the synthesized WAV reply.
              </div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_scenario_notes_card(scenario) -> None:  # type: ignore[no-untyped-def]
    st.markdown(
        f"""
        <div class="section-card scenario-note-card">
          <div class="section-title">📚 Scenario Notes</div>
          <div class="scenario-note-title">{scenario.title}</div>
          <div class="scenario-note-body">{scenario.guidance}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_latest_structured_output(result: PipelineResult | None) -> None:
    if result is None:
        return
    st.markdown('<div class="section-title latest-output-title">Latest Structured Output</div>', unsafe_allow_html=True)
    st.code(
        json.dumps(
            result.llm.structured_output.model_dump(mode="json"),
            indent=2,
        )
    )


def render_result(result: PipelineResult, settings) -> None:  # type: ignore[no-untyped-def]
    st.markdown(
        """
        <div class="result-banner">
          <div class="result-banner-title">Session Result</div>
          <div class="result-banner-copy">Your latest transcript, coach reply, and voice output are ready.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    transcript_json_path, llm_json_path = artifact_paths(result, settings)

    top_left, top_right = st.columns(2, gap="large")
    with top_left:
        st.markdown(
            content_card(
                "📝 Student Transcript",
                result.asr.final_transcript or "[empty transcript]",
                tone="sky",
            ),
            unsafe_allow_html=True,
        )
    with top_right:
        st.markdown(
            content_card(
                "💬 Coach Reply",
                result.llm.structured_output.ai_reply,
                tone="mint",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="feedback-bubble">{result.llm.structured_output.feedback}</div>',
            unsafe_allow_html=True,
        )

    metrics_cols = st.columns(4)
    metrics_cols[0].metric("ASR", f"{result.asr.latency_sec:.2f}s")
    metrics_cols[1].metric("LLM First Token", f"{result.llm.first_token_sec:.2f}s")
    metrics_cols[2].metric("LLM Full", f"{result.llm.full_response_sec:.2f}s")
    metrics_cols[3].metric("Total", f"{result.total_latency_sec:.2f}s")

    detail_left, detail_right = st.columns([0.95, 1.05], gap="large")
    with detail_left:
        st.markdown(
            content_card("🔊 AI Voice Reply", "Listen to the coach voice below.", tone="yellow"),
            unsafe_allow_html=True,
        )
        audio_path = Path(result.tts.combined_audio_file)
        if audio_path.exists():
            st.audio(audio_path.read_bytes(), format="audio/wav")
        st.markdown(
            f'<div class="mini-caption">TTS chunks used: {result.tts.chunk_count}</div>',
            unsafe_allow_html=True,
        )

        entities = result.llm.structured_output.detected_entities or ["none"]
        st.markdown(
            content_card("🏷️ Detected Entities", entity_chips(entities), tone="teal", body_is_html=True),
            unsafe_allow_html=True,
        )

    with detail_right:
        st.markdown(
            content_card("🌟 Scenario Output", "Structured output from the current run.", tone="coral"),
            unsafe_allow_html=True,
        )
        st.json(
            {
                "should_continue": result.llm.structured_output.should_continue,
                "next_step": result.llm.structured_output.next_step,
                "detected_entities": result.llm.structured_output.detected_entities,
                "audio_file": result.tts.combined_audio_file,
            }
        )

    with st.expander("Artifacts"):
        st.code(
            "\n".join(
                [
                    f"Transcript JSON: {transcript_json_path}",
                    f"LLM JSON: {llm_json_path}",
                    f"Reply WAV: {result.tts.combined_audio_file}",
                ]
            )
        )
        if transcript_json_path.exists():
            st.download_button(
                "Download Transcript JSON",
                data=transcript_json_path.read_bytes(),
                file_name=transcript_json_path.name,
                mime="application/json",
            )
        if llm_json_path.exists():
            st.download_button(
                "Download LLM JSON",
                data=llm_json_path.read_bytes(),
                file_name=llm_json_path.name,
                mime="application/json",
            )

