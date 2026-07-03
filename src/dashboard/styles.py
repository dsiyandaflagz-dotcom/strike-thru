from __future__ import annotations


CSS = """
<style>
:root {
  --st-bg: #050A0F;
  --st-panel: #0D151E;
  --st-panel-2: #111A24;
  --st-border: #1D2A34;
  --st-accent: #16A34A;
  --st-bright: #22C55E;
  --st-text: #F8FAFC;
  --st-muted: #94A3B8;
  --st-warning: #EAB308;
  --st-error: #EF4444;
}
.stApp { background: var(--st-bg); color: var(--st-text); }
[data-testid="stSidebar"] { background: #071018; border-right: 1px solid var(--st-border); }
.strike-logo img { width: 238px; max-height: 82px; object-fit: contain; }
[data-testid="stSidebar"] [data-testid="stImage"] img { width: 238px; max-height: 86px; object-fit: contain; border-radius: 8px; margin: .35rem 0 1.1rem 0; }
.strike-brand-text { padding: 10px 4px 18px 4px; }
.strike-brand-name { font-size: 1.15rem; font-weight: 800; color: var(--st-text); letter-spacing: 0; }
.strike-brand-tagline { font-size: .82rem; color: var(--st-muted); }
.strike-page-title { margin: 0 0 .1rem 0; font-size: 2rem; font-weight: 800; color: var(--st-text); letter-spacing: 0; }
.strike-subtitle { margin-bottom: 1.1rem; color: var(--st-muted); }
.strike-card { background: var(--st-panel); border: 1px solid var(--st-border); border-radius: 8px; padding: 1rem; margin: .55rem 0 .9rem 0; }
.strike-card h3 { margin-top: 0; font-size: 1rem; }
.strike-metric-label { color: var(--st-muted); font-size: .78rem; }
.strike-metric-value { color: var(--st-text); font-size: 1.25rem; font-weight: 800; }
.strike-badge { display: inline-block; border: 1px solid var(--st-border); background: var(--st-panel-2); border-radius: 999px; padding: .18rem .55rem; margin: .15rem .2rem .15rem 0; font-size: .78rem; color: var(--st-muted); }
.strike-badge.ok { border-color: #14532D; color: #BBF7D0; background: rgba(22,163,74,.16); }
.strike-badge.warn { border-color: #713F12; color: #FEF08A; background: rgba(234,179,8,.13); }
.strike-badge.err { border-color: #7F1D1D; color: #FECACA; background: rgba(239,68,68,.13); }
.strike-divider { height: 1px; background: var(--st-border); margin: 1rem 0; }
div.stButton > button { width: 100%; justify-content: flex-start; border: 1px solid var(--st-border); background: #0D151E; color: var(--st-text); border-radius: 8px; min-height: 2.45rem; padding-left: 1rem; }
div.stButton > button:hover { border-color: var(--st-accent); color: var(--st-bright); }
.strike-nav-active { width: 100%; border: 1px solid var(--st-accent); background: rgba(22,163,74,.18); color: var(--st-text); border-radius: 8px; min-height: 2.45rem; padding: .58rem 1rem; margin: .25rem 0 .45rem 0; font-weight: 700; box-shadow: inset 3px 0 0 var(--st-bright); }
</style>
"""


def load_css(streamlit) -> None:
    if hasattr(streamlit, "markdown"):
        streamlit.markdown(CSS, unsafe_allow_html=True)

# Fallback: hide Streamlit automatic multipage sidebar navigation.
STREAMLIT_AUTO_NAV_HIDE_CSS = """
section[data-testid="stSidebarNav"] {
    display: none !important;
}

div[data-testid="stSidebarNav"] {
    display: none !important;
}
"""

def get_streamlit_auto_nav_hide_css() -> str:
    return STREAMLIT_AUTO_NAV_HIDE_CSS + SIDEBAR_BUTTON_FOCUS_FIX_CSS

SIDEBAR_BUTTON_FOCUS_FIX_CSS = '''
/* Strike-Thru sidebar button focus fix.
   Prevents the previously clicked button from looking like the active page. */
div[data-testid="stSidebar"] button:focus,
div[data-testid="stSidebar"] button:focus-visible,
div[data-testid="stSidebar"] button:active {
    border-color: rgba(34, 197, 94, 0.35) !important;
    box-shadow: none !important;
    outline: none !important;
}
'''
