"""pages/historico.py – Análisis histórico y tendencias de 6 meses."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import io
from utils.data_store import init_state, calcular_proyecciones, get_dias_mes, REGIONES, ZONAS, SUCURSALES


def _excel_download(df, filename):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False)
    return buf.getvalue()


def show():
    init_state()
    ss = st.session_state

    st.markdown("""
    <div class="page-header">
        <h1>📈 Análisis Histórico y Tendencias</h1>
        <p>Evolución de consumos en piezas y gasto en pesos de los últimos 6 meses</p>
        <span class="header-badge">TENDENCIAS · 6 MESES</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Filtros jerárquicos ─────────────────────────────────────────────────
    st.markdown('<div class="section-title">Filtros de Jerarquía Geográfica</div>', unsafe_allow_html=True)
    all_sucursales = [s for zlist in SUCURSALES.values() for s in zlist]
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        reg_sel = st.selectbox("Región", ["Todas"]+REGIONES, key="hist_reg")
    with fc2:
        if reg_sel != "Todas":
            zon_opts = ["Todas"] + ZONAS[reg_sel]
        else:
            zon_opts = ["Todas"] + [z for zl in ZONAS.values() for z in zl]
        zon_sel = st.selectbox("Zona", zon_opts, key="hist_zon")
    with fc3:
        if zon_sel != "Todas":
            suc_opts = ["Todas"] + SUCURSALES.get(zon_sel,[])
        else:
            suc_opts = ["Todas"] + all_sucursales
        suc_sel = st.selectbox("Sucursal", suc_opts, key="hist_suc")
    with fc4:
        art_opts = ["Todos"] + sorted(ss.historico_df["clave"].unique().tolist())
        art_sel = st.selectbox("Artículo", art_opts, key="hist_art")

    # ── Filtrar histórico ──────────────────────────────────────────────────
    hist = ss.historico_df.copy()
    if reg_sel != "Todas": hist = hist[hist["region"] == reg_sel]
    if zon_sel != "Todas": hist = hist[hist["zona"]   == zon_sel]
    if suc_sel != "Todas": hist = hist[hist["sucursal"]== suc_sel]
    if art_sel != "Todos": hist = hist[hist["clave"]   == art_sel]

    # ── Evolución mensual agregada ─────────────────────────────────────────
    evol = hist.groupby("periodo").agg(
        consumo_pzs=("consumo_piezas","sum"),
        importe=("importe","sum"),
        articulos=("clave","nunique"),
    ).reset_index().sort_values("periodo")

    # Mes actual (proyección)
    proy = calcular_proyecciones(ss.consumo_mes_df, ss.fecha_corte)
    if reg_sel != "Todas": proy = proy[proy["region"] == reg_sel]
    if zon_sel != "Todas": proy = proy[proy["zona"]   == zon_sel]
    if suc_sel != "Todas": proy = proy[proy["sucursal"]== suc_sel]
    if art_sel != "Todos": proy = proy[proy["clave"]   == art_sel]

    mes_actual = ss.fecha_corte.strftime("%Y-%m")
    proy_total_pzs = proy["proyeccion_mes_pzs"].sum()
    proy_total_imp = proy["proyeccion_importe"].sum()

    # ── Variación % proyección vs promedio histórico ─────────────────────
    prom_hist_pzs = evol["consumo_pzs"].mean()
    prom_hist_imp = evol["importe"].mean()
    var_pzs_pct   = ((proy_total_pzs / prom_hist_pzs) - 1) * 100 if prom_hist_pzs > 0 else 0
    var_imp_pct   = ((proy_total_imp / prom_hist_imp) - 1) * 100 if prom_hist_imp > 0 else 0

    k1, k2, k3, k4 = st.columns(4)
    with k1: st.metric("Consumo Prom Histórico (pzs)", f"{prom_hist_pzs:,.0f}")
    with k2: st.metric(f"Proyección {mes_actual} (pzs)", f"{proy_total_pzs:,.0f}",
                        delta=f"{var_pzs_pct:+.1f}% vs hist.")
    with k3: st.metric("Gasto Prom Histórico ($)", f"${prom_hist_imp:,.0f}")
    with k4: st.metric(f"Proyección {mes_actual} ($)", f"${proy_total_imp:,.0f}",
                        delta=f"{var_imp_pct:+.1f}% vs hist.")

    # ── Gráfica de líneas: consumo histórico + proyección ─────────────────
    st.markdown('<div class="section-title" style="margin-top:1rem">Evolución de Consumo (Piezas)</div>',
                unsafe_allow_html=True)
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=evol["periodo"], y=evol["consumo_pzs"],
        name="Consumo histórico", mode="lines+markers",
        line=dict(color="#00a3ff", width=2.5),
        marker=dict(size=7, color="#00a3ff"),
        fill="tozeroy", fillcolor="rgba(0,163,255,0.08)",
    ))
    fig1.add_trace(go.Scatter(
        x=[evol["periodo"].iloc[-1], mes_actual],
        y=[evol["consumo_pzs"].iloc[-1], proy_total_pzs],
        name="Proyección actual", mode="lines+markers",
        line=dict(color="#00d4aa", width=2, dash="dash"),
        marker=dict(size=9, color="#00d4aa", symbol="star"),
    ))
    fig1.add_hline(y=prom_hist_pzs, line_dash="dot", line_color="#3a5a6a",
                    annotation_text=f"Promedio: {prom_hist_pzs:,.0f}", annotation_font_color="#6a8fa5")
    fig1.update_layout(
        height=320, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9d8e3")),
        xaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
        yaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
        margin=dict(t=20,b=10,l=10,r=10),
    )
    st.plotly_chart(fig1, use_container_width=True)

    # ── Gráfica de barras: gasto ─────────────────────────────────────────
    st.markdown('<div class="section-title">Evolución de Gasto ($)</div>', unsafe_allow_html=True)
    colors = ["#00a3ff"] * len(evol)
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=evol["periodo"], y=evol["importe"],
        name="Gasto histórico", marker_color=colors,
        marker_line=dict(color="#1e3a4a", width=1),
    ))
    fig2.add_trace(go.Bar(
        x=[mes_actual], y=[proy_total_imp],
        name="Proyección", marker_color="#00d4aa",
        marker_line=dict(color="#1e3a4a", width=1),
    ))
    fig2.add_hline(y=prom_hist_imp, line_dash="dot", line_color="#3a5a6a",
                    annotation_text=f"Promedio: ${prom_hist_imp:,.0f}", annotation_font_color="#6a8fa5")
    fig2.update_layout(
        height=320, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9d8e3")),
        xaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
        yaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
        margin=dict(t=20,b=10,l=10,r=10), barmode="group",
    )
    st.plotly_chart(fig2, use_container_width=True)

    # ── Desglose por artículo ───────────────────────────────────────────────
    if art_sel == "Todos":
        st.markdown('<div class="section-title">Consumo por Artículo (últimos 6 meses acumulado)</div>',
                    unsafe_allow_html=True)
        art_evol = hist.groupby(["clave","periodo"]).agg(
            consumo_pzs=("consumo_piezas","sum"),
            importe=("importe","sum"),
        ).reset_index().sort_values("periodo")

        fig3 = px.line(
            art_evol, x="periodo", y="consumo_pzs", color="clave",
            labels={"consumo_pzs":"Piezas","periodo":"Período","clave":"Artículo"},
        )
        fig3.update_layout(
            height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9d8e3", size=9)),
            xaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
            yaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
            margin=dict(t=20,b=10,l=10,r=10),
        )
        st.plotly_chart(fig3, use_container_width=True)

    # ── Tabla comparativa ──────────────────────────────────────────────────
    st.markdown('<div class="section-title">Tabla Comparativa Histórica</div>', unsafe_allow_html=True)
    tabla = evol.copy()
    tabla.loc[len(tabla)] = {
        "periodo": f"{mes_actual} (PROY)",
        "consumo_pzs": proy_total_pzs,
        "importe": proy_total_imp,
        "articulos": tabla["articulos"].iloc[-1],
    }
    tabla["var_pzs_pct"] = tabla["consumo_pzs"].pct_change() * 100
    tabla["var_imp_pct"] = tabla["importe"].pct_change() * 100
    tabla.columns = ["Período","Consumo (pzs)","Gasto ($)","Artículos","Var. Pzs %","Var. Gasto %"]
    st.dataframe(tabla.style.format({
        "Consumo (pzs)":"{:,.0f}","Gasto ($)":"${:,.0f}",
        "Var. Pzs %":"{:+.1f}%","Var. Gasto %":"{:+.1f}%",
    }), use_container_width=True, height=280)

    col_exp, _ = st.columns([1,4])
    with col_exp:
        st.download_button(
            "📥 Exportar histórico",
            data=_excel_download(tabla,"comparativo_historico.xlsx"),
            file_name="comparativo_historico.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
