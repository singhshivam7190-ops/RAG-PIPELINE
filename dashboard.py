"""
AdStitch Licensing Intelligence — Streamlit Dashboard
Presents the FastAPI backend (module4_query/api.py) over HTTP.
"""

import os
import requests
import streamlit as st

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AdStitch · Licensing Intelligence",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp { background: #0e1117; }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #111827 0%, #0e1117 100%);
        border-right: 1px solid #1f2937;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; background: transparent; border-bottom: 1px solid #1f2937; padding-bottom: 4px; }
    .stTabs [data-baseweb="tab"] { background: #1a2035; border-radius: 8px 8px 0 0; padding: 8px 22px; color: #9ca3af; font-weight: 500; border: 1px solid #1f2937; border-bottom: none; transition: all 0.2s ease; }
    .stTabs [aria-selected="true"] { background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%); color: #ffffff !important; border-color: #4f46e5; }
    .stTabs [data-baseweb="tab"]:hover { color: #e5e7eb; }
    [data-testid="metric-container"] { background: #1a2035; border: 1px solid #1f2937; border-radius: 12px; padding: 16px 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.4); }
    .streamlit-expanderHeader { background: #1a2035 !important; border-radius: 8px !important; border: 1px solid #1f2937 !important; color: #e5e7eb !important; font-weight: 500 !important; }
    .streamlit-expanderContent { background: #111827 !important; border: 1px solid #1f2937 !important; border-top: none !important; border-radius: 0 0 8px 8px !important; padding: 12px 16px !important; }
    .stButton > button { background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%); color: white; border: none; border-radius: 8px; padding: 8px 24px; font-weight: 600; font-size: 14px; transition: all 0.2s ease; box-shadow: 0 4px 12px rgba(79,70,229,0.35); }
    .stButton > button:hover { transform: translateY(-1px); box-shadow: 0 6px 20px rgba(79,70,229,0.55); }
    .stButton > button:disabled { background: #374151 !important; box-shadow: none !important; transform: none !important; color: #6b7280 !important; }
    .stTextInput > div > div > input, .stTextArea > div > div > textarea { background: #1a2035 !important; border: 1px solid #374151 !important; border-radius: 8px !important; color: #f3f4f6 !important; font-family: 'Inter', sans-serif !important; }
    .stTextInput > div > div > input:focus, .stTextArea > div > div > textarea:focus { border-color: #4f46e5 !important; box-shadow: 0 0 0 2px rgba(79,70,229,0.25) !important; }
    .badge { display: inline-block; padding: 6px 18px; border-radius: 9999px; font-weight: 700; font-size: 15px; letter-spacing: 0.04em; text-transform: uppercase; }
    .badge-cleared  { background: rgba(16,185,129,.15); color: #34d399; border: 1px solid rgba(16,185,129,.4); }
    .badge-restricted { background: rgba(239,68,68,.15); color: #f87171; border: 1px solid rgba(239,68,68,.4); }
    .badge-no-agreement { background: rgba(245,158,11,.15); color: #fbbf24; border: 1px solid rgba(245,158,11,.4); }
    .pill-online  { color: #34d399; font-weight: 700; }
    .pill-offline { color: #f87171; font-weight: 700; }
    hr { border-color: #1f2937; }
    .legal-quote { background: #111827; border-left: 3px solid #4f46e5; border-radius: 4px; padding: 10px 14px; font-size: 13px; color: #9ca3af; margin-top: 6px; font-style: italic; white-space: pre-wrap; word-break: break-word; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Config ────────────────────────────────────────────────────────────────────
API_BASE = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = 30


# ── Helpers ───────────────────────────────────────────────────────────────────
def _get(path: str):
    try:
        r = requests.get(f"{API_BASE}{path}", timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def _post(path: str, body: dict):
    try:
        r = requests.post(f"{API_BASE}{path}", json=body, timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def check_health():
    data = _get("/health")
    if data is None:
        return False, "Offline — connection failed"
    message = data.get("message", "")
    docs    = data.get("documents_in_db", "?")
    return True, f"{message}  ·  {docs} docs indexed"


def verdict_badge(verdict: str) -> str:
    v = verdict.upper()
    css = "badge-cleared" if "CLEARED" in v else ("badge-restricted" if "RESTRICTED" in v else "badge-no-agreement")
    return f'<span class="badge {css}">{verdict}</span>'


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚖️ AdStitch")
    st.markdown("**Licensing Intelligence Platform**")
    st.divider()

    online, health_msg = check_health()
    if online:
        st.markdown('<p class="pill-online">🟢 Engine Online</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="pill-offline">🔴 Engine Offline</p>', unsafe_allow_html=True)
    st.caption(health_msg)

    st.divider()
    st.markdown(
        """
**About**

AdStitch scans your ad-tech licensing contracts so you always know
what actions are *cleared*, *restricted*, or missing coverage entirely.

- Connect your documents via the ingestion pipeline
- Query individual actions in the **Query Tester** tab
- Audit entire campaign plans in the **Bulk Audit** tab

Powered by Ollama + ChromaDB.
        """
    )
    st.divider()
    st.caption(f"API → `{API_BASE}`")


# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("# ⚖️ AdStitch Licensing Intelligence")
st.markdown("Real-time licensing compliance checks for your advertising operations.")

if not online:
    st.warning(
        "⚠️ **Engine offline.** The AdStitch API is unreachable. "
        "Start the backend with `uvicorn module4_query.api:app --port 8000` then refresh.",
        icon="🚨",
    )

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_overview, tab_query, tab_audit = st.tabs(
    ["📊 Overview", "🔍 Query Tester", "🗂️ Bulk Audit"]
)


# ════════════════════════════════════════════════════════
# TAB 1 · OVERVIEW
# ════════════════════════════════════════════════════════
with tab_overview:
    st.markdown("### Engine Status")
    c0, c1, c2 = st.columns(3)
    data_h = _get("/health")
    docs_count = data_h.get("documents_in_db", "N/A") if data_h else "N/A"
    with c0:
        st.metric("API Status", "🟢 Online" if online else "🔴 Offline")
    with c1:
        st.metric("Documents Indexed", str(docs_count))
    with c2:
        st.metric("API Base URL", API_BASE)

    st.divider()
    st.markdown("### Quick Reference — Verdict Types")
    v1, v2, v3 = st.columns(3)
    with v1:
        st.markdown(
            '<div style="background:#0e2a1a;border:1px solid #166534;border-radius:12px;padding:20px">'
            "<h4 style='color:#34d399'>✅ CLEARED</h4>"
            "<p style='color:#9ca3af;font-size:13px'>A valid agreement or clause covers this action. "
            "Permissible under the indexed contracts.</p></div>",
            unsafe_allow_html=True,
        )
    with v2:
        st.markdown(
            '<div style="background:#2a0e0e;border:1px solid #991b1b;border-radius:12px;padding:20px">'
            "<h4 style='color:#f87171'>🚫 RESTRICTED</h4>"
            "<p style='color:#9ca3af;font-size:13px'>A clause explicitly restricts this action. "
            "Proceed with caution or seek legal counsel.</p></div>",
            unsafe_allow_html=True,
        )
    with v3:
        st.markdown(
            '<div style="background:#2a1e0e;border:1px solid #92400e;border-radius:12px;padding:20px">'
            "<h4 style='color:#fbbf24'>⚠️ NO AGREEMENT ON FILE</h4>"
            "<p style='color:#9ca3af;font-size:13px'>No relevant clause was found. "
            "This is a coverage gap — action may be unprotected.</p></div>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("### How to Use")
    st.markdown(
        """
| Tab | Purpose |
|-----|---------|
| **Query Tester** | Type a single ad action and get an instant verdict with supporting legal citations. |
| **Bulk Audit** | Paste a list of planned actions (one per line) — get metrics and a breakdown by outcome. |
        """
    )


# ════════════════════════════════════════════════════════
# TAB 2 · QUERY TESTER
# ════════════════════════════════════════════════════════
with tab_query:
    st.markdown("### 🔍 Single-Action Query")
    st.markdown(
        "Describe the ad action you want to check. "
        "The engine retrieves the most relevant contract clauses and classifies the action."
    )

    query_text = st.text_input(
        "Action description",
        placeholder="e.g. Run retargeted video ads on YouTube for luxury automotive brand",
        key="query_input",
        label_visibility="collapsed",
    )
    query_valid = bool(query_text and query_text.strip())
    run_query_btn = st.button(
        "⚡ Check Licensing",
        key="btn_query",
        disabled=(not query_valid or not online),
    )

    if not online:
        st.caption("🔴 Submit disabled — engine is offline.")
    elif not query_valid:
        st.caption("Enter an action description to enable the check.")

    if run_query_btn and query_valid:
        with st.spinner("Consulting the AdStitch AI Engine…"):
            result = _post("/query", {"action_description": query_text.strip()})

        if result is None:
            st.error("Could not reach the AdStitch engine — check uvicorn/Ollama are running.")
        else:
            verdict   = result.get("verdict", "UNKNOWN")
            reasoning = result.get("reasoning", "")
            citations = result.get("citations", [])

            st.divider()
            vcol, rcol = st.columns([1, 2])
            with vcol:
                st.markdown("#### Verdict")
                st.markdown(verdict_badge(verdict), unsafe_allow_html=True)
            with rcol:
                st.markdown("#### AI Reasoning")
                st.markdown(
                    f'<div style="background:#1a2035;border-radius:10px;padding:14px 18px;'
                    f'border:1px solid #1f2937;color:#d1d5db;font-size:14px;line-height:1.6">'
                    f"{reasoning or '<em>No reasoning returned.</em>'}</div>",
                    unsafe_allow_html=True,
                )

            st.divider()
            st.markdown(f"#### 📎 Citations ({len(citations)})")

            if not citations:
                st.info(
                    "No citations returned for this query. "
                    "This may mean no contract clauses were retrieved above the similarity threshold."
                )
            else:
                for i, cit in enumerate(citations, 1):
                    field = cit.get("field", "Unknown field")
                    doc   = cit.get("contract_document", "Unknown document")
                    conf  = float(cit.get("confidence_match", 0.0))
                    quote = cit.get("raw_legal_quote", "")

                    with st.expander(f"📄 Citation {i} — {field} · {doc}", expanded=(i == 1)):
                        cc1, cc2 = st.columns([1, 2])
                        with cc1:
                            st.markdown("**Confidence Match**")
                            pct = min(max(conf, 0.0), 1.0)
                            st.progress(pct, text=f"{pct*100:.1f}%")
                        with cc2:
                            st.markdown("**Source Document**")
                            st.markdown(
                                f'<span style="color:#818cf8;font-weight:600">{doc}</span>'
                                f'  <span style="color:#6b7280;font-size:12px">· {field}</span>',
                                unsafe_allow_html=True,
                            )
                        if quote:
                            st.markdown("**Legal Clause Excerpt**")
                            st.markdown(f'<div class="legal-quote">{quote}</div>', unsafe_allow_html=True)
                        else:
                            st.caption("No clause text available.")


# ════════════════════════════════════════════════════════
# TAB 3 · BULK AUDIT
# ════════════════════════════════════════════════════════
with tab_audit:
    st.markdown("### 🗂️ Bulk Licensing Audit")
    st.markdown(
        "Enter one planned ad action per line. "
        "The engine audits all actions and returns metrics plus per-action details."
    )

    raw_actions = st.text_area(
        "Planned actions (one per line)",
        placeholder=(
            "Run pre-roll video ads on Hulu for CPG brand\n"
            "Serve contextual display ads on news publisher network\n"
            "Launch geo-targeted push notifications via mobile DSP"
        ),
        height=180,
        key="audit_input",
        label_visibility="collapsed",
    )

    actions = [a.strip() for a in raw_actions.splitlines() if a.strip()]
    audit_valid = len(actions) > 0
    label = f"🔎 Audit {len(actions)} Action{'s' if len(actions) != 1 else ''}"
    run_audit_btn = st.button(label, key="btn_audit", disabled=(not audit_valid or not online))

    if not online:
        st.caption("🔴 Submit disabled — engine is offline.")
    elif not audit_valid:
        st.caption("Enter at least one action to enable the audit.")
    else:
        st.caption(f"Ready to audit **{len(actions)}** action(s).")

    if run_audit_btn and audit_valid:
        with st.spinner(f"Auditing {len(actions)} action(s) — this may take a moment…"):
            result = _post("/audit-gaps", {"actions": actions})

        if result is None:
            st.error("Could not reach the AdStitch engine — check uvicorn/Ollama are running.")
        else:
            metrics = result.get("metrics", {})
            details = result.get("details", {})

            total        = metrics.get("total_audited", 0)
            cleared_n    = metrics.get("cleared_actions", 0)
            restricted_n = metrics.get("restricted_actions", 0)
            gaps_n       = metrics.get("missing_coverage_gaps", 0)

            st.divider()
            st.markdown("#### 📊 Audit Summary")
            m0, m1, m2, m3 = st.columns(4)
            with m0: st.metric("Total Audited", total)
            with m1: st.metric("✅ Cleared", cleared_n)
            with m2: st.metric("🚫 Restricted", restricted_n)
            with m3: st.metric("⚠️ Coverage Gaps", gaps_n)

            st.markdown("#### Distribution")
            import pandas as pd
            chart_df = pd.DataFrame({
                "Outcome": ["Cleared", "Restricted", "No Agreement (Gap)"],
                "Count":   [cleared_n, restricted_n, gaps_n],
            })

            try:
                import plotly.express as px
                fig = px.bar(
                    chart_df, x="Outcome", y="Count", color="Outcome",
                    color_discrete_map={
                        "Cleared": "#10b981",
                        "Restricted": "#ef4444",
                        "No Agreement (Gap)": "#f59e0b",
                    },
                    text="Count", template="plotly_dark",
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(26,32,53,1)",
                    font_color="#d1d5db",
                    showlegend=False,
                    margin=dict(l=20, r=20, t=20, b=20),
                    height=260,
                )
                fig.update_traces(textposition="outside")
                st.plotly_chart(fig, use_container_width=True)
            except ImportError:
                st.bar_chart(chart_df.set_index("Outcome"))

            st.divider()
            st.markdown("#### 📋 Action Details")

            # Cleared
            cleared_items = details.get("cleared", [])
            with st.expander(f"✅ Cleared ({len(cleared_items)})", expanded=True):
                if not cleared_items:
                    st.markdown("_None_")
                else:
                    for item in cleared_items:
                        action    = item.get("planned_action", "")
                        reasoning = item.get("reasoning", "")
                        sources   = item.get("sources", [])
                        st.markdown(f"**{action}**")
                        if reasoning:
                            st.caption(reasoning)
                        if sources:
                            src_txt = " · ".join(f"`{s.get('file','?')}`" for s in sources)
                            st.markdown(
                                f"<span style='color:#6b7280;font-size:12px'>Sources: {src_txt}</span>",
                                unsafe_allow_html=True,
                            )
                        st.markdown("---")

            # Restricted
            restricted_items = details.get("restricted", [])
            with st.expander(f"🚫 Restricted ({len(restricted_items)})", expanded=True):
                if not restricted_items:
                    st.markdown("_None_")
                else:
                    for item in restricted_items:
                        action    = item.get("planned_action", "")
                        reasoning = item.get("reasoning", "")
                        sources   = item.get("sources", [])
                        st.markdown(f"**{action}**")
                        if reasoning:
                            st.caption(reasoning)
                        for s in sources:
                            clause = s.get("clause", "")
                            fname  = s.get("file", "?")
                            if clause:
                                st.markdown(
                                    f'<div class="legal-quote">📄 {fname}: {clause}</div>',
                                    unsafe_allow_html=True,
                                )
                        st.markdown("---")

            # Gaps
            gap_items = details.get("gaps", [])
            with st.expander(f"⚠️ Coverage Gaps ({len(gap_items)})", expanded=True):
                if not gap_items:
                    st.markdown("_None_")
                else:
                    for item in gap_items:
                        action = item.get("planned_action", "")
                        st.markdown(
                            f'<div style="background:#2a1e0e;border:1px solid #92400e;'
                            f'border-radius:8px;padding:12px 16px;margin-bottom:8px">'
                            f"<span style='color:#fbbf24;font-weight:600'>{action}</span><br>"
                            f"<span style='color:#9ca3af;font-size:12px'>"
                            f"No matching licensing clause found. This action may be unprotected — "
                            f"consider obtaining the relevant agreement.</span></div>",
                            unsafe_allow_html=True,
                        )
