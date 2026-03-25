import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st

st.set_page_config(
    page_title="Control de Consumos · Productos de Limpieza",
    page_icon="🧹",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Estilos globales ──────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=Space+Mono:wght@400;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0f1923;
    border-right: 1px solid #1e3a4a;
}
section[data-testid="stSidebar"] * { color: #c9d8e3 !important; }
section[data-testid="stSidebar"] .stRadio label { color: #c9d8e3 !important; }

/* Main background */
.main .block-container { padding-top: 1.5rem; max-width: 1400px; }

/* Metric cards */
.metric-card {
    background: linear-gradient(135deg, #0d2233 0%, #0a1a28 100%);
    border: 1px solid #1e3a4a;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #00d4aa, #00a3ff);
}
.metric-label { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.12em; color: #6a8fa5; font-weight: 600; }
.metric-value { font-family: 'Space Mono', monospace; font-size: 1.7rem; color: #e8f4fb; font-weight: 700; margin: 0.3rem 0 0.2rem; }
.metric-delta { font-size: 0.8rem; color: #00d4aa; }
.metric-delta.neg { color: #ff5c5c; }

/* Alert badges */
.alert-critical { background:#2d0a0a; border:1px solid #ff4444; border-radius:8px; padding:0.6rem 1rem; color:#ff8080; font-size:0.85rem; }
.alert-warning  { background:#2a1e00; border:1px solid #ffa500; border-radius:8px; padding:0.6rem 1rem; color:#ffcc66; font-size:0.85rem; }
.alert-ok       { background:#001f14; border:1px solid #00d4aa; border-radius:8px; padding:0.6rem 1rem; color:#00d4aa; font-size:0.85rem; }

/* Section headers */
.section-title {
    font-family: 'Space Mono', monospace;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.18em;
    color: #00d4aa;
    border-bottom: 1px solid #1e3a4a;
    padding-bottom: 0.5rem;
    margin-bottom: 1rem;
}

/* Data tables */
.dataframe { font-size: 0.82rem !important; }
thead tr th { background:#0d2233 !important; color:#00d4aa !important; font-family:'Space Mono',monospace; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #00d4aa, #00a3ff);
    color: #0a1a28;
    font-weight: 700;
    border: none;
    border-radius: 8px;
    padding: 0.5rem 1.5rem;
    font-family: 'DM Sans', sans-serif;
    letter-spacing: 0.04em;
}
.stButton > button:hover { opacity: 0.88; }

/* Page header */
.page-header {
    background: linear-gradient(135deg, #0d2233, #0a1520);
    border: 1px solid #1e3a4a;
    border-radius: 14px;
    padding: 1.5rem 2rem;
    margin-bottom: 1.5rem;
    position: relative;
    overflow: hidden;
}
.page-header h1 {
    font-family: 'Space Mono', monospace;
    font-size: 1.3rem;
    color: #e8f4fb;
    margin: 0 0 0.3rem;
}
.page-header p { color: #6a8fa5; font-size: 0.9rem; margin: 0; }
.header-badge {
    display:inline-block;
    background: rgba(0,212,170,0.12);
    border: 1px solid #00d4aa;
    color: #00d4aa;
    font-size: 0.72rem;
    font-family: 'Space Mono', monospace;
    padding: 0.2rem 0.6rem;
    border-radius: 20px;
    margin-top: 0.5rem;
}
</style>
""", unsafe_allow_html=True)

# ── Navigation ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding:1rem 0 1.5rem; border-bottom:1px solid #1e3a4a; margin-bottom:1.5rem;">
        <div style="font-family:'Space Mono',monospace; font-size:0.7rem; color:#00d4aa; letter-spacing:0.18em; text-transform:uppercase;">Sistema de Control</div>
        <div style="font-size:1.1rem; color:#e8f4fb; font-weight:600; margin-top:0.3rem;">Productos de Limpieza</div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navegación",
        [
            "🏠  Dashboard Principal",
            "📦  Catálogo de Artículos",
            "📤  Carga de Información SAP",
            "📊  Indicadores y Proyecciones",
            "🚨  Alertas y Desviaciones",
            "📈  Análisis Histórico",
            "📧  Notificaciones",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown('<div style="font-size:0.72rem; color:#3a5a6a;">POC v1.0 · Marzo 2026</div>', unsafe_allow_html=True)

# ── Route to pages ────────────────────────────────────────────────────────────
if "Dashboard" in page:
    from pages import dashboard; dashboard.show()
elif "Catálogo" in page:
    from pages import catalogo; catalogo.show()
elif "Carga" in page:
    from pages import carga_sap; carga_sap.show()
elif "Indicadores" in page:
    from pages import indicadores; indicadores.show()
elif "Alertas" in page:
    from pages import alertas; alertas.show()
elif "Histórico" in page:
    from pages import historico; historico.show()
elif "Notificaciones" in page:
    from pages import notificaciones; notificaciones.show()
