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
            --card: rgba(255, 255, 255, 0.96);
            --line: rgba(31, 42, 68, 0.08);
            --shadow: 0 18px 40px rgba(53, 90, 137, 0.12);
          }

          html, body, [class*="css"] {
            font-family: "Nunito", "Trebuchet MS", "Segoe UI", "Arial Rounded MT Bold", sans-serif;
          }

          .stApp {
            background:
              radial-gradient(circle at top left, rgba(190, 235, 255, 0.72), transparent 30%),
              radial-gradient(circle at 90% 10%, rgba(221, 248, 239, 0.8), transparent 24%),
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
            width: 60px;
            height: 60px;
            object-fit: contain;
            border-radius: 18px;
            background: linear-gradient(180deg, #ffffff 0%, #eefcff 100%);
            box-shadow: var(--shadow);
            padding: 0.35rem;
          }

          .sidebar-title {
            color: var(--text);
            font-size: 1.35rem;
            font-weight: 800;
            line-height: 1.1;
          }

          .sidebar-badge, .section-pill {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            background: rgba(18, 184, 176, 0.14);
            color: var(--teal);
            padding: 0.28rem 0.7rem;
            font-size: 0.8rem;
            font-weight: 800;
          }

          .sidebar-section-label {
            color: var(--text);
            font-size: 0.86rem;
            font-weight: 800;
            margin: 1rem 0 0.55rem 0;
          }

          .summary-card, .section-card, .content-card, .status-card, .chat-shell,
          .practice-input-shell, .chat-empty-state, .result-banner {
            background: var(--card);
            border-radius: 24px;
            border: 1px solid var(--line);
            box-shadow: var(--shadow);
          }

          .summary-card, .section-card, .chat-shell, .practice-input-shell, .chat-empty-state {
            padding: 1.05rem 1.15rem;
            margin-bottom: 1rem;
          }

          .page-intro-card {
            background: linear-gradient(180deg, #ffffff 0%, #effaff 100%);
          }

          .summary-card-title, .section-title, .content-title, .chat-shell-title,
          .practice-input-title, .result-banner-title {
            color: var(--text);
            font-size: 1.04rem;
            font-weight: 800;
            line-height: 1.3;
          }

          .summary-card-body, .section-copy, .content-body, .chat-shell-copy,
          .practice-input-copy, .mini-caption {
            color: var(--muted);
            font-size: 0.94rem;
            line-height: 1.58;
            margin-top: 0.35rem;
          }

          .section-title-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            flex-wrap: wrap;
          }

          .snapshot-item {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            color: var(--text);
            font-size: 0.94rem;
            font-weight: 700;
            margin-top: 0.72rem;
            line-height: 1.45;
          }

          .snapshot-item span {
            width: 24px;
            text-align: center;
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

          .feedback-bubble, .practice-feedback-chip, .active-source-banner {
            border-radius: 999px;
            background: rgba(255, 216, 90, 0.24);
            color: var(--text);
            font-size: 0.86rem;
            font-weight: 800;
            line-height: 1.5;
          }

          .feedback-bubble {
            border-radius: 18px;
            padding: 0.8rem 0.95rem;
            margin: -0.05rem 0 1rem;
          }

          .practice-feedback-chip, .active-source-banner {
            display: inline-flex;
            padding: 0.45rem 0.8rem;
            margin-bottom: 0.9rem;
          }

          .chat-empty-state {
            text-align: center;
            padding: 1.8rem 1.25rem;
          }

          .chat-empty-state img {
            width: 84px;
            height: 84px;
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

          .preview-label {
            margin: 0.25rem 0 0.45rem;
            color: var(--muted);
            font-size: 0.86rem;
            font-weight: 800;
          }

          .trace-card {
            display: grid;
            gap: 0.75rem;
          }

          .trace-step {
            display: grid;
            grid-template-columns: 18px 1fr;
            gap: 0.7rem;
            align-items: start;
          }

          .trace-dot {
            width: 16px;
            height: 16px;
            margin-top: 0.14rem;
            border-radius: 50%;
            background: linear-gradient(180deg, #12B8B0 0%, #71d9d4 100%);
            box-shadow: 0 0 0 5px rgba(18, 184, 176, 0.12);
          }

          .trace-step-title {
            color: var(--text);
            font-size: 0.95rem;
            font-weight: 800;
          }

          .trace-step-copy {
            color: var(--muted);
            font-size: 0.88rem;
            line-height: 1.45;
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
          }

          .stButton > button[kind="primary"] {
            background: linear-gradient(180deg, #ff7b76 0%, #ff5a5f 100%);
            color: white;
            box-shadow: 0 14px 28px rgba(255, 90, 95, 0.22);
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
            .message-stack {
              max-width: 100%;
            }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )
