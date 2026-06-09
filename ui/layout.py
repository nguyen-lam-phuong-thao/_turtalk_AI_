from __future__ import annotations

from config.scenarios import DEFAULT_SCENARIO_ID, SCENARIOS
from ui.components import mascot_data_uri, timeline_html

import streamlit as st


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
            format_func=lambda item: f"☕ {SCENARIOS[item].title}",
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
            <div class="sidebar-section-label">Scenario Summary</div>
            <div class="summary-card">
              <div class="summary-card-title">Ordering a drink at a coffee shop</div>
              <div class="summary-card-body">{scenario.description}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        timeline_items = [
            "Record your voice",
            "Upload optional audio",
            "AI Processing",
            "Get feedback",
        ]
        st.markdown('<div class="sidebar-section-label">Flow</div>', unsafe_allow_html=True)
        st.markdown(timeline_html(timeline_items), unsafe_allow_html=True)

    return scenario_id, reference_transcript


def render_top_header() -> None:
    st.markdown(
        """
        <div class="topbar">
          <div class="topbar-spacer"></div>
          <div class="topbar-pills">
            <span class="top-pill connected">Connected</span>
            <span class="top-pill level">Level A1-A2</span>
            <span class="top-pill student">Student ▾</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_debug_paths(app_log_path, eval_log_path) -> None:  # type: ignore[no-untyped-def]
    with st.expander("Debug Info"):
        st.write(f"App log: {app_log_path}")
        st.write(f"Eval log: {eval_log_path}")
        if app_log_path.exists():
            log_lines = app_log_path.read_text(encoding="utf-8").splitlines()[-20:]
            st.code("\n".join(log_lines))

