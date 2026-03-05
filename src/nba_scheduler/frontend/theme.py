from __future__ import annotations

import streamlit as st


def apply_broadcast_theme() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Rajdhani:wght@400;500;600;700&display=swap');

            .stApp {
                background:
                    radial-gradient(circle at 20% 10%, rgba(0, 166, 251, 0.25), transparent 35%),
                    radial-gradient(circle at 80% 15%, rgba(255, 77, 109, 0.22), transparent 35%),
                    linear-gradient(160deg, #0A1020 0%, #111C32 42%, #08111E 100%);
                color: #E8F4FF;
            }

            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, rgba(8, 17, 30, 0.95), rgba(10, 16, 32, 0.95));
                border-right: 1px solid rgba(91, 192, 235, 0.35);
            }

            h1, h2, h3 {
                font-family: 'Bebas Neue', sans-serif;
                letter-spacing: 0.8px;
            }

            p, li, div, label, span {
                font-family: 'Rajdhani', sans-serif;
            }

            .metric-card {
                border: 1px solid rgba(91, 192, 235, 0.4);
                border-radius: 14px;
                padding: 0.9rem 1rem;
                background: linear-gradient(145deg, rgba(25, 48, 80, 0.62), rgba(10, 16, 32, 0.88));
                box-shadow: 0 10px 24px rgba(0, 0, 0, 0.25);
                min-height: 112px;
            }

            .metric-title {
                font-size: 0.86rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #A7C7E7;
            }

            .metric-value {
                font-size: 2rem;
                line-height: 1.0;
                font-weight: 700;
                margin-top: 0.35rem;
                color: #F8FCFF;
            }

            .metric-sub {
                font-size: 0.82rem;
                color: #B6D9F6;
                margin-top: 0.25rem;
            }

            @media (max-width: 900px) {
                .metric-value {
                    font-size: 1.65rem;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
