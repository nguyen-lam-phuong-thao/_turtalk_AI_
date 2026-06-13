from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.schemas.outputs import PipelineResult
from ui.components import artifact_paths, content_card, entity_chips


def render_dashboard_tab(settings, scenario, result: PipelineResult | None) -> None:  # type: ignore[no-untyped-def]
    st.markdown(
        f"""
        <div class="section-card page-intro-card">
          <div class="section-title">Latest result</div>
          <div class="section-copy">
            Summary of the latest speaking run for <strong>{scenario.title}</strong>.
            Use the AI Trace tab for step-by-step internals.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result is None:
        render_empty_dashboard()
        return

    render_result_summary(result)
    render_result(result, settings)


def render_empty_dashboard() -> None:
    st.markdown(
        """
        <div class="section-card empty-dashboard-card">
          <div class="section-title">No run yet</div>
          <div class="section-copy">Open Practice, record or upload audio, then run the speaking coach.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_result_summary(result: PipelineResult) -> None:
    cols = st.columns(4)
    cols[0].metric("ASR", f"{result.asr.latency_sec:.2f}s")
    cols[1].metric("LLM First Token", f"{result.llm.first_token_sec:.2f}s")
    cols[2].metric("LLM Full", f"{result.llm.full_response_sec:.2f}s")
    cols[3].metric("Total", f"{result.total_latency_sec:.2f}s")


def render_result(result: PipelineResult, settings) -> None:  # type: ignore[no-untyped-def]
    transcript_json_path, llm_json_path = artifact_paths(result, settings)

    top_left, top_right = st.columns(2, gap="large")
    with top_left:
        st.markdown(
            content_card(
                "Student Transcript",
                result.asr.final_transcript or "[empty transcript]",
                tone="sky",
            ),
            unsafe_allow_html=True,
        )
    with top_right:
        st.markdown(
            content_card(
                "Coach Reply",
                result.llm.structured_output.ai_reply,
                tone="mint",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="feedback-bubble">{result.llm.structured_output.feedback}</div>',
            unsafe_allow_html=True,
        )

    detail_left, detail_right = st.columns([0.95, 1.05], gap="large")
    with detail_left:
        render_audio_reply(result)
        render_detected_entities(result)
    with detail_right:
        render_structured_output(result)

    render_artifacts(transcript_json_path, llm_json_path, result)


def render_audio_reply(result: PipelineResult) -> None:
    st.markdown(
        content_card("AI Voice Reply", "Listen to the synthesized coach reply.", tone="yellow"),
        unsafe_allow_html=True,
    )
    audio_path = Path(result.tts.combined_audio_file)
    if audio_path.exists():
        st.audio(audio_path.read_bytes(), format="audio/wav")
    else:
        st.info("No TTS audio file found for this run.")
    st.markdown(
        f'<div class="mini-caption">TTS chunks: {result.tts.chunk_count}</div>',
        unsafe_allow_html=True,
    )


def render_detected_entities(result: PipelineResult) -> None:
    entities = result.llm.structured_output.detected_entities or ["none"]
    st.markdown(
        content_card("Detected Entities", entity_chips(entities), tone="teal", body_is_html=True),
        unsafe_allow_html=True,
    )


def render_structured_output(result: PipelineResult) -> None:
    st.markdown(
        content_card("Structured Output", "Parsed state returned by the LLM.", tone="coral"),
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

    with st.expander("Full structured output"):
        st.code(
            json.dumps(
                result.llm.structured_output.model_dump(mode="json"),
                indent=2,
                ensure_ascii=False,
            )
        )


def render_artifacts(transcript_json_path: Path, llm_json_path: Path, result: PipelineResult) -> None:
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
