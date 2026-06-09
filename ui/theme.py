from __future__ import annotations

import streamlit as st


def render_theme() -> None:
    st.markdown(
        """
        <style>
          :root {
            --teal: #12B8B0;
            --sky: #BEEBFF;
            --mint: #DDF8EF;
            --yellow: #FFD85A;
            --coral: #FF5A5F;
            --text: #1F2A44;
            --muted: #5D6B82;
            --bg: #F7FBFF;
            --card: rgba(255, 255, 255, 0.96);
            --line: rgba(31, 42, 68, 0.08);
            --shadow: 0 18px 40px rgba(53, 90, 137, 0.12);
          }

          html, body, [class*="css"] {
            font-family: "Nunito", "Trebuchet MS", "Segoe UI", "Arial Rounded MT Bold", sans-serif;
          }

          .stApp {
            background:
              radial-gradient(circle at top left, rgba(190, 235, 255, 0.86), transparent 32%),
              radial-gradient(circle at 90% 10%, rgba(221, 248, 239, 0.92), transparent 24%),
              linear-gradient(180deg, #f7fbff 0%, #fbfaf5 100%);
            color: var(--text);
          }

          [data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(243,251,255,0.98) 100%);
            border-right: 1px solid rgba(31, 42, 68, 0.06);
          }

          [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.1rem;
          }

          .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 0.9rem;
            padding: 0.8rem 0.25rem 1rem;
          }

          .sidebar-brand img {
            width: 68px;
            height: 68px;
            object-fit: contain;
            border-radius: 20px;
            background: linear-gradient(180deg, #ffffff 0%, #eefcff 100%);
            box-shadow: var(--shadow);
            padding: 0.35rem;
          }

          .sidebar-title {
            color: var(--text);
            font-size: 1.45rem;
            font-weight: 800;
            line-height: 1.1;
          }

          .sidebar-badge {
            margin-top: 0.3rem;
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            background: rgba(18, 184, 176, 0.14);
            color: var(--teal);
            padding: 0.26rem 0.7rem;
            font-size: 0.82rem;
            font-weight: 800;
          }

          .sidebar-section-label {
            color: var(--text);
            font-size: 0.86rem;
            font-weight: 800;
            margin: 1rem 0 0.55rem 0;
          }

          .summary-card, .timeline-card {
            background: linear-gradient(180deg, #ecfbff 0%, #f4feff 100%);
            border: 1px solid rgba(18, 184, 176, 0.10);
            border-radius: 22px;
            box-shadow: var(--shadow);
            padding: 1rem;
          }

          .summary-card-title {
            color: var(--text);
            font-size: 0.98rem;
            font-weight: 800;
            margin-bottom: 0.45rem;
          }

          .summary-card-body {
            color: var(--muted);
            font-size: 0.92rem;
            line-height: 1.55;
          }

          .timeline-item {
            display: grid;
            grid-template-columns: 18px 1fr;
            gap: 0.7rem;
            align-items: start;
            position: relative;
            padding-bottom: 0.8rem;
          }

          .timeline-item:last-child {
            padding-bottom: 0;
          }

          .timeline-item:not(:last-child)::after {
            content: "";
            position: absolute;
            left: 8px;
            top: 16px;
            width: 2px;
            height: calc(100% - 2px);
            background: rgba(18, 184, 176, 0.28);
          }

          .timeline-dot {
            width: 16px;
            height: 16px;
            margin-top: 0.12rem;
            border-radius: 50%;
            background: linear-gradient(180deg, #12B8B0 0%, #71d9d4 100%);
            box-shadow: 0 0 0 5px rgba(18, 184, 176, 0.12);
          }

          .timeline-copy {
            color: var(--text);
            font-size: 0.93rem;
            font-weight: 700;
            line-height: 1.45;
          }

          .topbar {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            margin: 0.2rem 0 1rem;
          }

          .topbar-pills {
            display: flex;
            gap: 0.55rem;
            flex-wrap: wrap;
          }

          .top-pill {
            display: inline-flex;
            align-items: center;
            padding: 0.45rem 0.85rem;
            border-radius: 999px;
            font-size: 0.84rem;
            font-weight: 800;
            color: var(--text);
            background: rgba(255,255,255,0.92);
            border: 1px solid rgba(31,42,68,0.08);
            box-shadow: 0 10px 20px rgba(53,90,137,0.08);
          }

          .top-pill.connected {
            color: #0f9f95;
            background: rgba(221, 248, 239, 0.96);
          }

          .practice-hero, .dashboard-hero {
            display: grid;
            grid-template-columns: minmax(0, 1.18fr) minmax(220px, 0.82fr);
            gap: 1rem;
            align-items: center;
            border-radius: 32px;
            padding: 1.65rem 1.8rem;
            margin-bottom: 1.2rem;
            border: 1px solid rgba(255,255,255,0.68);
            box-shadow: var(--shadow);
          }

          .practice-hero {
            background: linear-gradient(135deg, #c7f3ff 0%, #ddf8ef 48%, #ffe896 100%);
          }

          .dashboard-hero {
            background: linear-gradient(135deg, #ffffff 0%, #eefcff 58%, #fff7d9 100%);
          }

          .practice-kicker, .dashboard-kicker {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            background: rgba(255,255,255,0.7);
            color: var(--teal);
            font-size: 0.82rem;
            font-weight: 800;
            padding: 0.34rem 0.8rem;
            margin-bottom: 0.95rem;
          }

          .practice-hero h1, .dashboard-hero h2 {
            margin: 0;
            color: var(--text);
            line-height: 1.08;
          }

          .practice-hero h1 {
            font-size: clamp(2rem, 3vw, 2.9rem);
          }

          .dashboard-hero h2 {
            font-size: clamp(1.6rem, 2.2vw, 2.2rem);
          }

          .practice-hero p, .dashboard-hero p {
            margin: 0.85rem 0 0;
            color: var(--muted);
            font-size: 1rem;
            line-height: 1.62;
          }

          .practice-hero-art, .dashboard-hero-art {
            position: relative;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 200px;
          }

          .practice-hero-art img, .dashboard-hero-art img {
            width: min(100%, 250px);
            height: auto;
            object-fit: contain;
            filter: drop-shadow(0 20px 24px rgba(53, 90, 137, 0.18));
          }

          .speech-bubble {
            position: absolute;
            top: 0.2rem;
            right: 0.3rem;
            background: #ffffff;
            color: var(--text);
            font-size: 0.88rem;
            font-weight: 800;
            border-radius: 22px;
            padding: 0.55rem 0.9rem;
            box-shadow: 0 10px 22px rgba(53, 90, 137, 0.12);
          }

          .speech-bubble::after {
            content: "";
            position: absolute;
            left: 16px;
            bottom: -10px;
            border: 10px solid transparent;
            border-top-color: #ffffff;
          }

          .chat-shell, .practice-input-shell, .section-card, .content-card, .status-card, .result-banner, .chat-empty-state {
            background: var(--card);
            border-radius: 28px;
            border: 1px solid var(--line);
            box-shadow: var(--shadow);
          }

          .chat-shell, .practice-input-shell, .chat-empty-state, .section-card {
            padding: 1.15rem 1.2rem;
            margin-bottom: 1rem;
          }

          .chat-shell-title, .practice-input-title, .section-title, .content-title, .result-banner-title {
            color: var(--text);
            font-size: 1.05rem;
            font-weight: 800;
            line-height: 1.3;
          }

          .chat-shell-copy, .practice-input-copy, .section-copy, .output-copy, .scenario-note-body, .student-subtitle, .mini-caption {
            color: var(--muted);
            font-size: 0.94rem;
            line-height: 1.58;
            margin-top: 0.35rem;
          }

          .chat-empty-state {
            text-align: center;
            padding: 2rem 1.25rem;
          }

          .chat-empty-state img {
            width: 96px;
            height: 96px;
            object-fit: contain;
            margin-bottom: 0.8rem;
          }

          .chat-empty-title {
            color: var(--text);
            font-size: 1.02rem;
            font-weight: 800;
          }

          .chat-empty-copy {
            color: var(--muted);
            font-size: 0.92rem;
            line-height: 1.56;
            max-width: 460px;
            margin: 0.45rem auto 0;
          }

          .message-row {
            display: flex;
            margin-bottom: 0.7rem;
          }

          .user-row {
            justify-content: flex-end;
          }

          .assistant-row {
            align-items: flex-start;
            gap: 0.65rem;
          }

          .assistant-avatar-wrap {
            flex: 0 0 auto;
          }

          .assistant-avatar {
            width: 42px;
            height: 42px;
            object-fit: contain;
            border-radius: 50%;
            background: rgba(255,255,255,0.92);
            padding: 0.22rem;
          }

          .message-stack {
            max-width: min(82%, 640px);
          }

          .message-meta {
            color: var(--muted);
            font-size: 0.76rem;
            font-weight: 700;
            margin-bottom: 0.28rem;
          }

          .user-meta {
            text-align: right;
          }

          .message-bubble {
            border-radius: 24px;
            padding: 0.85rem 1rem;
            font-size: 0.98rem;
            line-height: 1.62;
            word-break: break-word;
          }

          .user-bubble {
            background: linear-gradient(180deg, #ff7b76 0%, #ff5a5f 100%);
            color: #ffffff;
            border-bottom-right-radius: 10px;
          }

          .assistant-bubble {
            background: linear-gradient(180deg, #effaff 0%, #ffffff 100%);
            color: var(--text);
            border-bottom-left-radius: 10px;
          }

          .assistant-bubble-head {
            color: #127eaa;
            font-size: 0.82rem;
            font-weight: 800;
            margin-bottom: 0.35rem;
          }

          .practice-feedback-chip {
            display: inline-flex;
            align-items: center;
            margin: 0.1rem 0 1rem 3.2rem;
            padding: 0.45rem 0.8rem;
            border-radius: 999px;
            background: rgba(255, 216, 90, 0.22);
            color: var(--text);
            font-size: 0.82rem;
            font-weight: 800;
          }

          .practice-side-card {
            margin-bottom: 1rem;
          }

          .mint-card {
            background: linear-gradient(180deg, #effdf6 0%, #ffffff 100%);
          }

          .yellow-card {
            background: linear-gradient(180deg, #fff9df 0%, #ffffff 100%);
          }

          .progress-number {
            color: var(--teal);
            font-size: 2.2rem;
            font-weight: 800;
            line-height: 1;
            margin-top: 0.5rem;
          }

          .practice-input-shell {
            background: linear-gradient(180deg, #fff2f2 0%, #ffffff 100%);
          }

          .active-source-banner {
            margin: 0.1rem 0 0.95rem;
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            border-radius: 999px;
            background: rgba(18, 184, 176, 0.12);
            color: var(--text);
            padding: 0.42rem 0.9rem;
            font-size: 0.86rem;
            font-weight: 800;
          }

          .student-card {
            margin-bottom: 1rem;
          }

          .section-title-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            flex-wrap: wrap;
          }

          .section-pill {
            background: rgba(190, 235, 255, 0.72);
            color: #167da0;
            border-radius: 999px;
            padding: 0.35rem 0.7rem;
            font-size: 0.8rem;
            font-weight: 800;
          }

          .wave-card {
            margin-top: 0.95rem;
            display: grid;
            grid-template-columns: repeat(4, 18px) 1fr;
            gap: 0.45rem;
            align-items: center;
            background: linear-gradient(180deg, #fff5f5 0%, #fffdf7 100%);
            border-radius: 22px;
            padding: 1rem 1rem 1rem 0.9rem;
            border: 1px dashed rgba(255, 90, 95, 0.24);
          }

          .wave-bar {
            border-radius: 999px;
            background: linear-gradient(180deg, rgba(255,90,95,0.25) 0%, rgba(255,90,95,0.9) 100%);
          }

          .bar-a { height: 20px; }
          .bar-b { height: 34px; }
          .bar-c { height: 24px; }
          .bar-d { height: 42px; }

          .wave-text {
            padding-left: 0.45rem;
            color: var(--text);
            font-size: 0.92rem;
            font-weight: 700;
            line-height: 1.5;
          }

          .result-banner {
            padding: 1.05rem 1.2rem;
            margin: 0 0 1rem;
            background: linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(244, 254, 255, 0.98) 100%);
          }

          .result-banner-copy {
            margin-top: 0.28rem;
            color: var(--muted);
            font-size: 0.93rem;
          }

          .content-card {
            padding: 1rem 1.05rem;
            margin-bottom: 0.75rem;
          }

          .tone-sky { background: linear-gradient(180deg, #effaff 0%, #ffffff 100%); }
          .tone-mint { background: linear-gradient(180deg, #effdf6 0%, #ffffff 100%); }
          .tone-yellow { background: linear-gradient(180deg, #fff9df 0%, #ffffff 100%); }
          .tone-teal { background: linear-gradient(180deg, #edfefd 0%, #ffffff 100%); }
          .tone-coral { background: linear-gradient(180deg, #fff2f2 0%, #ffffff 100%); }

          .content-body {
            color: var(--text);
            font-size: 1rem;
            line-height: 1.7;
            margin-top: 0.45rem;
            word-break: break-word;
          }

          .feedback-bubble {
            margin: -0.05rem 0 1rem;
            background: rgba(255, 216, 90, 0.24);
            color: var(--text);
            border-radius: 18px;
            padding: 0.8rem 0.95rem;
            font-weight: 700;
            line-height: 1.55;
          }

          .status-card {
            padding: 1rem 1.05rem;
            background: linear-gradient(180deg, #effdf6 0%, #ffffff 100%);
            margin-bottom: 0.85rem;
          }

          .status-card ul {
            margin: 0.5rem 0 0;
            padding-left: 1.1rem;
            color: var(--muted);
          }

          .chip {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: rgba(18, 184, 176, 0.13);
            color: var(--teal);
            border-radius: 999px;
            padding: 0.33rem 0.7rem;
            margin: 0 0.42rem 0.42rem 0;
            font-size: 0.88rem;
            font-weight: 800;
          }

          .snapshot-item {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            color: var(--text);
            font-size: 0.94rem;
            font-weight: 700;
            margin-top: 0.82rem;
            line-height: 1.45;
          }

          .snapshot-item span {
            width: 24px;
            text-align: center;
          }

          .output-card {
            background: linear-gradient(180deg, #fff7d9 0%, #fffdf3 100%);
          }

          .output-card-row {
            display: grid;
            grid-template-columns: 68px 1fr;
            gap: 0.9rem;
            align-items: center;
          }

          .output-card-row img {
            width: 68px;
            height: 68px;
            object-fit: contain;
          }

          .scenario-note-title {
            color: var(--text);
            font-size: 0.96rem;
            font-weight: 800;
            margin-top: 0.25rem;
            margin-bottom: 0.35rem;
          }

          .latest-output-title {
            margin: 0.2rem 0 0.55rem;
          }

          .empty-dashboard-card {
            background: linear-gradient(180deg, #effaff 0%, #ffffff 100%);
          }

          .preview-label {
            margin: 0.25rem 0 0.45rem;
            color: var(--muted);
            font-size: 0.86rem;
            font-weight: 800;
          }

          .stTabs [data-baseweb="tab-list"] {
            gap: 0.6rem;
            margin-bottom: 0.95rem;
          }

          .stTabs [data-baseweb="tab"] {
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid rgba(31, 42, 68, 0.08);
            border-radius: 999px;
            padding: 0.48rem 1.05rem;
            color: var(--muted);
            font-weight: 800;
          }

          .stTabs [aria-selected="true"] {
            color: var(--teal) !important;
            background: rgba(221, 248, 239, 0.96) !important;
          }

          .stButton > button, .stDownloadButton > button {
            border-radius: 999px;
            border: none;
            font-weight: 800;
            min-height: 3rem;
            box-shadow: 0 14px 28px rgba(255, 90, 95, 0.22);
          }

          .stButton > button[kind="primary"] {
            background: linear-gradient(180deg, #ff7b76 0%, #ff5a5f 100%);
            color: white;
          }

          .stButton > button[kind="secondary"], .stDownloadButton > button {
            background: rgba(255,255,255,0.95);
            color: var(--text);
            border: 1px solid rgba(31,42,68,0.08);
            box-shadow: 0 12px 20px rgba(53, 90, 137, 0.08);
          }

          .stAudioInput button {
            border-radius: 999px !important;
            background: linear-gradient(180deg, #ff7b76 0%, #ff5a5f 100%) !important;
            color: #fff !important;
            border: none !important;
            font-weight: 800 !important;
            box-shadow: 0 14px 28px rgba(255, 90, 95, 0.22) !important;
            min-height: 3.15rem !important;
          }

          .stSelectbox label, .stTextInput label {
            color: var(--text);
            font-weight: 800;
          }

          [data-testid="stMetric"] {
            background: rgba(255,255,255,0.92);
            border: 1px solid rgba(31,42,68,0.08);
            padding: 0.8rem 0.9rem;
            border-radius: 20px;
            box-shadow: 0 12px 22px rgba(53, 90, 137, 0.08);
          }

          [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
            color: var(--text);
          }

          .stAlert {
            border-radius: 20px;
          }

          @media (max-width: 980px) {
            .practice-hero, .dashboard-hero {
              grid-template-columns: 1fr;
              text-align: left;
            }

            .practice-hero-art, .dashboard-hero-art {
              min-height: 180px;
            }

            .message-stack {
              max-width: 100%;
            }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )
