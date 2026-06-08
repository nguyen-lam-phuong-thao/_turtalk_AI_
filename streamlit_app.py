from __future__ import annotations

import hashlib
import json
from pathlib import Path

import streamlit as st

from config.scenarios import DEFAULT_SCENARIO_ID, SCENARIOS
from src.app_factory import build_file_pipeline, build_settings
from src.schemas.outputs import PipelineResult


APP_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = APP_DIR / "outputs" / "uploads"


def main() -> None:
    st.set_page_config(
        page_title="Turtalk AI Speaking Coach",
        page_icon="🎙️",
        layout="wide",
    )
    _render_theme()

    st.markdown(
        """
        <div class="hero">
          <div class="hero-kicker">Turtalk AI Speaking Coach</div>
          <h1>Record once. Review transcript, coach reply, and voice output.</h1>
          <p>
            This demo uses the current file pipeline: local streaming ASR, streaming LLM,
            chunked Piper TTS, plus transcript/JSON/audio artifacts.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    settings = build_settings()
    pipeline = build_file_pipeline(settings)

    with st.sidebar:
        scenario_id = st.selectbox(
            "Scenario",
            options=list(SCENARIOS.keys()),
            index=list(SCENARIOS.keys()).index(DEFAULT_SCENARIO_ID),
            format_func=lambda item: SCENARIOS[item].title,
        )
        reference_transcript = st.text_input(
            "Reference Transcript",
            help="Optional. Used only for WER calculation.",
        )
        scenario = SCENARIOS[scenario_id]
        st.markdown("**Scenario**")
        st.write(scenario.title)
        st.caption(scenario.description)
        st.markdown("**Flow**")
        st.write("Audio -> ASR -> LLM -> Piper TTS -> transcript/text/audio outputs")

    left_col, right_col = st.columns([1.1, 0.9], gap="large")

    with left_col:
        st.markdown("### Student Input")
        record_tab, upload_tab = st.tabs(["Record", "Upload"])

        recorded_audio = None
        uploaded_audio = None

        with record_tab:
            recorded_audio = st.audio_input(
                "Record your voice",
                sample_rate=16000,
                key="recorded_audio",
            )
            if recorded_audio is not None:
                st.audio(recorded_audio)

        with upload_tab:
            uploaded_audio = st.file_uploader(
                "Upload a WAV or M4A file",
                type=["wav", "m4a"],
                accept_multiple_files=False,
                key="uploaded_audio",
            )
            if uploaded_audio is not None:
                st.audio(uploaded_audio)

        selected_audio = recorded_audio or uploaded_audio

        if st.button(
            "Run Speaking Coach",
            type="primary",
            use_container_width=True,
            disabled=selected_audio is None,
        ):
            if selected_audio is None:
                st.warning("Record or upload an audio file first.")
            else:
                audio_path = _persist_uploaded_audio(selected_audio)
                status_box = st.empty()
                status_box.markdown(
                    _status_card(
                        "Pipeline running",
                        [
                            "Input audio saved",
                            "ASR -> LLM -> TTS now running",
                            "Artifacts will appear after completion",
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
                        )
                    except Exception as exc:
                        status_box.empty()
                        st.error(str(exc))
                        _render_debug_paths(
                            settings.paths.log_dir / "app.log",
                            settings.paths.eval_log_path,
                        )
                    else:
                        status_box.empty()
                        st.session_state["last_result"] = result.model_dump(mode="json")

        result = _get_last_result()
        if result is not None:
            _render_result(result, settings)

    with right_col:
        _render_side_panel(settings)


def _persist_uploaded_audio(uploaded_audio) -> Path:  # type: ignore[no-untyped-def]
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(uploaded_audio.name).suffix or ".wav"
    safe_name = _sanitize_name(Path(uploaded_audio.name).stem)
    digest = hashlib.sha1(uploaded_audio.getvalue()).hexdigest()[:8]
    output_path = UPLOADS_DIR / f"{safe_name}_{digest}{suffix}"
    output_path.write_bytes(uploaded_audio.getvalue())
    return output_path


def _get_last_result() -> PipelineResult | None:
    payload = st.session_state.get("last_result")
    if payload is None:
        return None
    return PipelineResult.model_validate(payload)


def _render_result(result: PipelineResult, settings) -> None:  # type: ignore[no-untyped-def]
    st.markdown("### Session Result")
    st.success("Pipeline completed successfully.")

    transcript_json_path, llm_json_path = _artifact_paths(result, settings)

    top_left, top_right = st.columns(2, gap="large")
    with top_left:
        st.markdown(
            _content_card("Student Transcript", result.asr.final_transcript or "[empty transcript]"),
            unsafe_allow_html=True,
        )
    with top_right:
        st.markdown(
            _content_card("AI Reply", result.llm.structured_output.ai_reply),
            unsafe_allow_html=True,
        )
        st.caption(result.llm.structured_output.feedback)

    metrics_cols = st.columns(4)
    metrics_cols[0].metric("ASR", f"{result.asr.latency_sec:.2f}s")
    metrics_cols[1].metric("LLM First Token", f"{result.llm.first_token_sec:.2f}s")
    metrics_cols[2].metric("LLM Full", f"{result.llm.full_response_sec:.2f}s")
    metrics_cols[3].metric("Total", f"{result.total_latency_sec:.2f}s")

    detail_left, detail_right = st.columns([0.95, 1.05], gap="large")
    with detail_left:
        st.markdown("#### AI Voice Reply")
        audio_path = Path(result.tts.combined_audio_file)
        if audio_path.exists():
            st.audio(audio_path.read_bytes(), format="audio/wav")
        st.caption(f"TTS chunks: {result.tts.chunk_count}")

        entities = result.llm.structured_output.detected_entities or ["none"]
        st.markdown("#### Detected Entities")
        st.markdown(_entity_chips(entities), unsafe_allow_html=True)

    with detail_right:
        st.markdown("#### Scenario Output")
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


def _artifact_paths(result: PipelineResult, settings) -> tuple[Path, Path]:  # type: ignore[no-untyped-def]
    audio_input_path = Path(result.asr.audio_input)
    stem = audio_input_path.stem
    transcript_json_path = settings.paths.transcript_dir / f"{stem}.json"
    llm_json_path = settings.paths.llm_dir / f"{stem}.json"
    return transcript_json_path, llm_json_path


def _render_side_panel(settings) -> None:  # type: ignore[no-untyped-def]
    st.markdown("### Setup Snapshot")
    st.markdown(
        _status_card(
            "Environment",
            [
                f"Scenario default: {settings.scenario_id}",
                f"ASR sample rate: {settings.asr.sample_rate}",
                f"TTS chunk token target: {settings.tts.chunk_tokens}",
            ],
        ),
        unsafe_allow_html=True,
    )

    st.markdown("### Expected Output")
    st.write("The UI should show the student's transcript, the coach reply text, and the synthesized WAV reply.")

    payload = st.session_state.get("last_result")
    if payload is not None:
        result = PipelineResult.model_validate(payload)
        st.markdown("### Latest Structured Output")
        st.code(
            json.dumps(
                result.llm.structured_output.model_dump(mode="json"),
                indent=2,
            )
        )


def _render_debug_paths(app_log_path: Path, eval_log_path: Path) -> None:
    with st.expander("Debug Info"):
        st.write(f"App log: {app_log_path}")
        st.write(f"Eval log: {eval_log_path}")
        if app_log_path.exists():
            log_lines = app_log_path.read_text(encoding="utf-8").splitlines()[-20:]
            st.code("\n".join(log_lines))


def _sanitize_name(name: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"_", "-"} else "_" for char in name)
    collapsed = "_".join(part for part in cleaned.split("_") if part)
    return collapsed or "student_audio"


def _entity_chips(entities: list[str]) -> str:
    return "".join(f'<span class="chip">{entity}</span>' for entity in entities)


def _content_card(title: str, body: str) -> str:
    return f"""
    <div class="content-card">
      <div class="content-title">{title}</div>
      <div class="content-body">{body}</div>
    </div>
    """


def _status_card(title: str, items: list[str]) -> str:
    list_items = "".join(f"<li>{item}</li>" for item in items)
    return f"""
    <div class="status-card">
      <div class="content-title">{title}</div>
      <ul>{list_items}</ul>
    </div>
    """


def _render_theme() -> None:
    st.markdown(
        """
        <style>
          .stApp {
            background:
              radial-gradient(circle at top left, rgba(255, 209, 102, 0.26), transparent 28%),
              radial-gradient(circle at top right, rgba(31, 122, 140, 0.18), transparent 30%),
              linear-gradient(180deg, #f6f3ee 0%, #fbfaf8 100%);
          }
          .hero {
            background: linear-gradient(135deg, #12343b 0%, #1f7a8c 55%, #f4b942 100%);
            color: #fffdf8;
            border-radius: 24px;
            padding: 28px 32px;
            margin-bottom: 1.25rem;
            box-shadow: 0 18px 40px rgba(18, 52, 59, 0.18);
          }
          .hero-kicker {
            letter-spacing: 0.14em;
            font-size: 0.78rem;
            text-transform: uppercase;
            opacity: 0.84;
            margin-bottom: 0.6rem;
          }
          .hero h1 {
            margin: 0 0 0.65rem 0;
            font-size: 2.25rem;
            line-height: 1.12;
          }
          .hero p {
            margin: 0;
            max-width: 760px;
            font-size: 1rem;
            line-height: 1.55;
          }
          .content-card, .status-card {
            background: rgba(255, 255, 255, 0.82);
            border: 1px solid rgba(18, 52, 59, 0.08);
            border-radius: 20px;
            padding: 18px 18px 16px 18px;
            box-shadow: 0 10px 25px rgba(18, 52, 59, 0.08);
            margin-bottom: 1rem;
            backdrop-filter: blur(8px);
          }
          .content-title {
            color: #12343b;
            font-size: 0.86rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 0.65rem;
          }
          .content-body {
            color: #1f2933;
            font-size: 1.12rem;
            line-height: 1.6;
            white-space: pre-wrap;
          }
          .status-card ul {
            margin: 0;
            padding-left: 1.1rem;
            color: #334e57;
          }
          .chip {
            display: inline-block;
            background: #12343b;
            color: #fff9f0;
            border-radius: 999px;
            padding: 0.28rem 0.72rem;
            margin: 0 0.38rem 0.38rem 0;
            font-size: 0.9rem;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
