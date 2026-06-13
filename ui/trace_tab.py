from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import streamlit as st

from src.schemas.outputs import PipelineResult
from ui.components import artifact_paths, content_card


def render_trace_tab(settings, scenario, result: PipelineResult | None) -> None:  # type: ignore[no-untyped-def]
    st.markdown(
        f"""
        <div class="section-card page-intro-card">
          <div class="section-title">AI Trace</div>
          <div class="section-copy">
            Step-by-step view of how the latest audio input becomes transcript, coach reply,
            structured feedback, and voice output for <strong>{scenario.title}</strong>.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result is None:
        st.markdown(
            """
            <div class="section-card empty-dashboard-card">
              <div class="section-title">No trace yet</div>
              <div class="section-copy">Run one speaking attempt in Practice to populate this trace.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    transcript_json_path, llm_json_path = artifact_paths(result, settings)
    render_trace_overview(result)
    render_pipeline_timeline(result)
    render_trace_details(result, transcript_json_path, llm_json_path)


def render_trace_overview(result: PipelineResult) -> None:
    st.markdown(
        f"""
        <div class="section-card trace-overview-card">
          <div class="section-title-row">
            <div class="section-title">Run Overview</div>
            <div class="section-pill">{result.run_id}</div>
          </div>
          <div class="snapshot-item"><span>🎙️</span><strong>Input:</strong> {result.asr.audio_input}</div>
          <div class="snapshot-item"><span>🔊</span><strong>Output:</strong> {result.tts.combined_audio_file}</div>
          <div class="snapshot-item"><span>⏱️</span><strong>Total latency:</strong> {result.total_latency_sec:.2f}s</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    input_path = Path(result.asr.audio_input)
    if input_path.exists():
        st.audio(input_path.read_bytes())


def render_pipeline_timeline(result: PipelineResult) -> None:
    steps = [
        ("Audio saved", Path(result.asr.audio_input).name),
        ("ASR completed", f"{result.asr.latency_sec:.2f}s"),
        ("LLM first token", f"{result.llm.first_token_sec:.2f}s"),
        ("LLM full response", f"{result.llm.full_response_sec:.2f}s"),
        ("TTS completed", f"{result.tts.chunk_count} chunk(s)"),
    ]
    items = "".join(
        f"""
        <div class="trace-step">
          <div class="trace-dot"></div>
          <div>
            <div class="trace-step-title">{title}</div>
            <div class="trace-step-copy">{detail}</div>
          </div>
        </div>
        """
        for title, detail in steps
    )
    st.markdown(f'<div class="section-card trace-card">{items}</div>', unsafe_allow_html=True)


def render_trace_details(result: PipelineResult, transcript_json_path: Path, llm_json_path: Path) -> None:
    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        st.markdown(
            content_card("ASR Transcript", result.asr.final_transcript or "[empty transcript]", tone="sky"),
            unsafe_allow_html=True,
        )
        render_json_expander("ASR model output", result.asr.model_dump(mode="json"))
        render_file_expander("Transcript artifact", transcript_json_path)

    with right_col:
        st.markdown(
            content_card("LLM Reply", result.llm.structured_output.ai_reply, tone="mint"),
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="feedback-bubble">{result.llm.structured_output.feedback}</div>',
            unsafe_allow_html=True,
        )
        render_json_expander("LLM model output", result.llm.model_dump(mode="json"))
        render_file_expander("LLM artifact", llm_json_path)

    st.markdown(
        content_card("TTS Output", f"Combined audio: {result.tts.combined_audio_file}", tone="yellow"),
        unsafe_allow_html=True,
    )
    output_audio_path = Path(result.tts.combined_audio_file)
    if output_audio_path.exists():
        st.audio(output_audio_path.read_bytes(), format="audio/wav")
    render_json_expander("TTS model output", result.tts.model_dump(mode="json"))


def render_json_expander(label: str, payload: Any) -> None:
    with st.expander(label):
        st.code(json.dumps(payload, indent=2, ensure_ascii=False))


def render_file_expander(label: str, path: Path) -> None:
    with st.expander(label):
        st.write(str(path))
        if not path.exists():
            st.info("Artifact file not found for this run.")
            return

        try:
            st.json(json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            st.code(path.read_text(encoding="utf-8"))
