from __future__ import annotations

import streamlit as st

from config.scenarios import SCENARIOS
from src.app_factory import build_file_pipeline, build_settings
from ui.dashboard_tab import render_dashboard_tab
from ui.layout import render_sidebar
from ui.practice_tab import render_practice_tab
from ui.state import (
    ensure_ui_state,
    get_last_result,
    sync_conversation_from_result,
    sync_scenario_state,
)
from ui.theme import render_theme
from ui.trace_tab import render_trace_tab


def run_app() -> None:
    st.set_page_config(
        page_title="Turtalk AI Speaking Coach",
        page_icon="🐢",
        layout="wide",
    )
    render_theme()

    settings = build_settings()
    pipeline = build_file_pipeline(settings)
    scenario_id, reference_transcript = render_sidebar()
    scenario = SCENARIOS[scenario_id]
    ensure_ui_state()
    sync_scenario_state(scenario_id)

    result = get_last_result()
    sync_conversation_from_result(result)

    practice_tab, dashboard_tab, trace_tab = st.tabs(
        ["Practice", "Results", "AI Trace"],
    )

    with practice_tab:
        render_practice_tab(
            pipeline=pipeline,
            settings=settings,
            scenario_id=scenario_id,
            scenario=scenario,
            reference_transcript=reference_transcript,
        )

    with dashboard_tab:
        render_dashboard_tab(
            settings=settings,
            scenario=scenario,
            result=get_last_result(),
        )

    with trace_tab:
        render_trace_tab(
            settings=settings,
            scenario=scenario,
            result=get_last_result(),
        )
