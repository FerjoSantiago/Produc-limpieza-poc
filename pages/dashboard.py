"""pages/dashboard.py – Dashboard principal con KPIs y resumen ejecutivo."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from utils.data_store import init_state, calcular_proyecciones, calcular_promedio_historico, get_dias_mes, LIMITES


def _kpi(label, value, delta=None, neg=False):
    delta_html = ""
    if delta is not None:
        cls = "neg" if neg else ""
        arrow = "▼" if neg else "▲"
        delta_html = f'<div class="metric-delta {cls}">{arrow} {delta}</div>'
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {delta_html}
    </div>"""


def show():
    init_state()
    ss = st.session_state

    st.markdown("""
    <div class="page-header">
        <h1>🏠 Dashboard Principal</h1>
        <p>Resumen ejecutivo del control de consumos de productos de limpieza</p>
        <span class="header-badge">REVISIÓN SEMANAL</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Fecha de corte ──────────────────────────────────────────────────────
    col_f, _ = st.columns([2,5])
    with col_f:
        fecha = st.date_input("📅 Fecha de corte activa", value=ss.fecha_corte)
        if fecha != ss.fecha_corte:
            ss.fecha_corte = fecha

    dias_trans, dias_rest = get_dias_mes(ss.fecha_corte)
    dias_total = dias_trans + dias_rest

    # ── Cálculos ────────────────────────────────────────────────────────────
    cons_proy = calcular_proyecciones(ss.consumo_mes_df, ss.fecha_corte)
    prom_hist = calcular_promedio_historico(ss.historico_df)

    # Merge con límites
    limites = ss.limites_df.copy()
    cons_agg = cons_proy.groupby("clave").agg(
        proyeccion_pzs=("proyeccion_mes_pzs","sum"),
        consumo_real_pzs=("consumo_piezas_mes","sum"),
        importe_real=("importe_mes","sum"),
        proyeccion_imp=("proyeccion_importe","sum"),
    ).reset_index()

    cons_agg = cons_agg.merge(limites, on="clave", how="left")
    alertas_max = cons_agg[cons_agg["proyeccion_pzs"] > cons_agg["max_piezas"]]

    total_real_pzs  = cons_agg["consumo_real_pzs"].sum()
    total_proy_pzs  = cons_agg["proyeccion_pzs"].sum()
    total_real_imp  = cons_agg["importe_real"].sum()
    total_proy_imp  = cons_agg["proyeccion_imp"].sum()
    n_alertas       = len(alertas_max)
    arts_criticos   = len(cons_agg[cons_agg["proyeccion_pzs"] > cons_agg["max_piezas"] * 1.2])

    # ── KPIs ────────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">Indicadores Clave del Período</div>', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: st.markdown(_kpi("Consumo Real (pzs)", f"{total_real_pzs:,.0f}"), unsafe_allow_html=True)
    with c2: st.markdown(_kpi("Proyección Mes (pzs)", f"{total_proy_pzs:,.0f}",
                               f"{((total_proy_pzs/total_real_pzs)-1)*100:.1f}% vs real"), unsafe_allow_html=True)
    with c3: st.markdown(_kpi("Gasto Real ($)", f"${total_real_imp:,.0f}"), unsafe_allow_html=True)
    with c4: st.markdown(_kpi("Proyección Gasto ($)", f"${total_proy_imp:,.0f}",
                               f"${total_proy_imp-total_real_imp:,.0f}", neg=(total_proy_imp > total_real_imp*1.1)),
                         unsafe_allow_html=True)
    with c5: st.markdown(_kpi("Artículos con Alerta", str(n_alertas),
                               f"{arts_criticos} críticos", neg=(n_alertas > 0)), unsafe_allow_html=True)

    st.markdown(f"""
    <div style="margin:0.8rem 0; padding:0.6rem 1rem; background:#0d1e2e; border-radius:8px; border:1px solid #1e3a4a; font-size:0.82rem; color:#6a8fa5;">
        📅 Día <b style="color:#e8f4fb">{dias_trans}</b> de {dias_total} &nbsp;|&nbsp;
        Días restantes: <b style="color:#e8f4fb">{dias_rest}</b> &nbsp;|&nbsp;
        Avance del mes: <b style="color:#00d4aa">{dias_trans/dias_total*100:.0f}%</b>
    </div>
    """, unsafe_allow_html=True)

    # ── Gráfica gauge avance mes + barras consumo vs proyección ────────────
    st.markdown('<div class="section-title" style="margin-top:1.5rem">Resumen Visual</div>', unsafe_allow_html=True)
    col_g1, col_g2 = st.columns([1, 2])

    with col_g1:
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=dias_trans / dias_total * 100,
            title={"text": "Avance del Mes", "font": {"color": "#c9d8e3", "size": 14}},
            number={"suffix": "%", "font": {"color": "#e8f4fb", "size": 32}},
            delta={"reference": 50, "valueformat": ".1f"},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#3a5a6a"},
                "bar": {"color": "#00d4aa"},
                "bgcolor": "#0d2233",
                "bordercolor": "#1e3a4a",
                "steps": [
                    {"range": [0, 33],  "color": "#0a1a28"},
                    {"range": [33, 66], "color": "#0d2233"},
                    {"range": [66, 100],"color": "#102030"},
                ],
                "threshold": {"line": {"color": "#00a3ff","width": 3}, "value": 80},
            }
        ))
        fig_gauge.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            height=260, margin=dict(t=40, b=10, l=30, r=30),
            font={"color": "#c9d8e3"},
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_g2:
        top10 = cons_agg.nlargest(10, "proyeccion_pzs").copy()
        top10["clave_short"] = top10["clave"]
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=top10["clave_short"], y=top10["consumo_real_pzs"],
            name="Consumo Real", marker_color="#00a3ff",
        ))
        fig_bar.add_trace(go.Bar(
            x=top10["clave_short"], y=top10["proyeccion_pzs"],
            name="Proyección Mes", marker_color="#00d4aa", opacity=0.7,
        ))
        fig_bar.add_trace(go.Scatter(
            x=top10["clave_short"], y=top10["max_piezas"],
            name="Límite Máx", mode="lines+markers",
            line=dict(color="#ff5c5c", dash="dot", width=2),
        ))
        fig_bar.update_layout(
            title=dict(text="Consumo Real vs Proyección vs Máximo (Top 10)", font=dict(color="#c9d8e3", size=13)),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9d8e3")),
            xaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
            yaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
            height=260, margin=dict(t=40, b=10, l=10, r=10),
            barmode="group",
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Alertas rápidas ────────────────────────────────────────────────────
    if not alertas_max.empty:
        st.markdown('<div class="section-title" style="margin-top:1rem">⚠️ Alertas Activas</div>', unsafe_allow_html=True)
        for _, row in alertas_max.iterrows():
            exceso = row["proyeccion_pzs"] - row["max_piezas"]
            tipo = "alert-critical" if exceso > row["max_piezas"] * 0.2 else "alert-warning"
            st.markdown(f"""
            <div class="{tipo}" style="margin-bottom:0.4rem;">
                <b>{row['clave']}</b> — Proyección: <b>{row['proyeccion_pzs']:,.0f} pzs</b>
                · Máximo: {row['max_piezas']} pzs
                · <b>Exceso: +{exceso:,.0f} pzs</b>
                · Importe proyectado: ${row['proyeccion_imp']:,.0f}
            </div>""", unsafe_allow_html=True)

    # ── Tabla resumen ───────────────────────────────────────────────────────
    st.markdown('<div class="section-title" style="margin-top:1.5rem">Resumen por Artículo</div>', unsafe_allow_html=True)
    tabla = cons_agg[["clave","consumo_real_pzs","proyeccion_pzs","importe_real","proyeccion_imp","min_piezas","max_piezas"]].copy()
    tabla.columns = ["Clave","Consumo Real (pzs)","Proyección (pzs)","Gasto Real ($)","Proyección Gasto ($)","Mín","Máx"]
    tabla["Estado"] = tabla.apply(
        lambda r: "🔴 CRÍTICO" if r["Proyección (pzs)"]>r["Máx"]*1.2
        else ("🟡 ALERTA" if r["Proyección (pzs)"]>r["Máx"] else "🟢 OK"),
        axis=1
    )
    st.dataframe(tabla.style.format({
        "Consumo Real (pzs)":"{:,.0f}", "Proyección (pzs)":"{:,.1f}",
        "Gasto Real ($)":"${:,.0f}", "Proyección Gasto ($)":"${:,.0f}",
    }), use_container_width=True, height=350)
