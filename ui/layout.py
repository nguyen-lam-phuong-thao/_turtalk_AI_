from __future__ import annotations

import streamlit as st

from config.scenarios import DEFAULT_SCENARIO_ID, SCENARIOS
from ui.components import mascot_data_uri


def render_sidebar() -> tuple[str, str]:
    scenario_options = list(SCENARIOS.keys())
    default_index = scenario_options.index(DEFAULT_SCENARIO_ID)

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
              <img src="{mascot_data_uri()}" alt="Turtalk mascot" />
              <div>
                <div class="sidebar-title">Turtalk</div>
                <div class="sidebar-badge">AI Speaking Coach</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sidebar-section-label">Scenario</div>', unsafe_allow_html=True)
        scenario_id = st.selectbox(
            "Scenario",
            options=scenario_options,
            index=default_index,
            format_func=lambda item: SCENARIOS[item].title,
            label_visibility="collapsed",
        )
        reference_transcript = st.text_input(
            "Reference Transcript",
            help="Optional. Used only for WER calculation.",
            placeholder="Optional transcript for comparison",
        )

        scenario = SCENARIOS[scenario_id]
        st.markdown(
            f"""
            <div class="sidebar-section-label">Current Setup</div>
            <div class="summary-card">
              <div class="summary-card-title">{scenario.title}</div>
              <div class="summary-card-body">{scenario.description}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return scenario_id, reference_transcript


def render_debug_paths(app_log_path, eval_log_path) -> None:  # type: ignore[no-untyped-def]
    with st.expander("Debug Info"):
        st.write(f"App log: {app_log_path}")
        st.write(f"Eval log: {eval_log_path}")
        if app_log_path.exists():
            log_lines = app_log_path.read_text(encoding="utf-8").splitlines()[-20:]
            st.code("\n".join(log_lines))
