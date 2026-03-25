"""pages/indicadores.py – Indicadores de consumo, costos y proyecciones."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import io
from utils.data_store import (
    init_state, calcular_proyecciones, calcular_promedio_historico, get_dias_mes,
    REGIONES, ZONAS, SUCURSALES
)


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
        <h1>📊 Indicadores y Proyecciones</h1>
        <p>Costos promedio, consumo proyectado y desviaciones por artículo</p>
        <span class="header-badge">ANÁLISIS SEMANAL</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Filtros ────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">Filtros</div>', unsafe_allow_html=True)
    fc1, fc2, fc3, fc4 = st.columns(4)
    all_sucursales = [s for zlist in SUCURSALES.values() for s in zlist]

    with fc1:
        reg_opts = ["Todas"] + REGIONES
        reg_sel = st.selectbox("Región", reg_opts, key="ind_reg")
    with fc2:
        if reg_sel != "Todas":
            zon_opts = ["Todas"] + ZONAS[reg_sel]
        else:
            zon_opts = ["Todas"] + [z for zl in ZONAS.values() for z in zl]
        zon_sel = st.selectbox("Zona", zon_opts, key="ind_zon")
    with fc3:
        if zon_sel != "Todas":
            suc_opts = ["Todas"] + SUCURSALES.get(zon_sel, [])
        else:
            suc_opts = ["Todas"] + all_sucursales
        suc_sel = st.selectbox("Sucursal", suc_opts, key="ind_suc")
    with fc4:
        art_opts = ["Todos"] + ss.articulos_df["clave"].tolist()
        art_sel = st.selectbox("Artículo", art_opts, key="ind_art")

    dias_trans, dias_rest = get_dias_mes(ss.fecha_corte)
    dias_total = dias_trans + dias_rest

    # ── Filtrar datos ───────────────────────────────────────────────────────
    cons = ss.consumo_mes_df.copy()
    proy = calcular_proyecciones(cons, ss.fecha_corte)
    prom = calcular_promedio_historico(ss.historico_df)

    for df in [proy, prom]:
        if reg_sel != "Todas": df.query(f"region == '{reg_sel}'", inplace=True)
        if zon_sel != "Todas": df.query(f"zona == '{zon_sel}'", inplace=True)
        if suc_sel != "Todas": df.query(f"sucursal == '{suc_sel}'", inplace=True)
        if art_sel != "Todos": df.query(f"clave == '{art_sel}'", inplace=True)

    # ── Merge proyección + promedio + límites ──────────────────────────────
    proy_agg = proy.groupby("clave").agg(
        consumo_real=("consumo_piezas_mes","sum"),
        proyeccion_pzs=("proyeccion_mes_pzs","sum"),
        precio_prom_actual=("precio_unitario","mean"),
        importe_real=("importe_mes","sum"),
        proyeccion_imp=("proyeccion_importe","sum"),
    ).reset_index()

    prom_agg = prom.groupby("clave").agg(
        consumo_hist_pzs=("consumo_prom_pzs","mean"),
        precio_hist=("precio_prom","mean"),
    ).reset_index()

    merged = proy_agg.merge(prom_agg, on="clave", how="left")
    merged = merged.merge(ss.limites_df, on="clave", how="left")

    # ── Desviaciones ────────────────────────────────────────────────────────
    merged["desv_pzs"]   = merged["proyeccion_pzs"] - merged["consumo_hist_pzs"]
    merged["desv_pct"]   = ((merged["proyeccion_pzs"] / merged["consumo_hist_pzs"]) - 1) * 100
    merged["desv_precio"] = ((merged["precio_prom_actual"] / merged["precio_hist"]) - 1) * 100
    merged["desv_imp"]   = merged["proyeccion_imp"] - (merged["consumo_hist_pzs"] * merged["precio_hist"])
    merged["vs_maximo"]  = ((merged["proyeccion_pzs"] / merged["max_piezas"]) * 100).round(1)
    merged["estado"] = merged.apply(
        lambda r: "🔴 CRÍTICO" if r["proyeccion_pzs"] > r["max_piezas"] * 1.2
        else ("🟡 ALERTA" if r["proyeccion_pzs"] > r["max_piezas"] else "🟢 OK"),
        axis=1
    )

    # ── KPIs rápidos ────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">Indicadores del Período Filtrado</div>', unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Consumo Real (pzs)", f"{merged['consumo_real'].sum():,.0f}")
    with k2:
        st.metric("Proyección Mes (pzs)", f"{merged['proyeccion_pzs'].sum():,.0f}",
                  delta=f"{merged['desv_pzs'].sum():+,.0f} vs histórico")
    with k3:
        st.metric("Gasto Real ($)", f"${merged['importe_real'].sum():,.0f}")
    with k4:
        st.metric("Proyección Gasto ($)", f"${merged['proyeccion_imp'].sum():,.0f}",
                  delta=f"${merged['desv_imp'].sum():+,.0f}")

    # ── Gráfica de desviaciones ─────────────────────────────────────────────
    st.markdown('<div class="section-title" style="margin-top:1rem">Proyección vs Histórico vs Máximo</div>',
                unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=merged["clave"], y=merged["consumo_hist_pzs"],
                         name="Prom. Histórico", marker_color="#3a5a6a"))
    fig.add_trace(go.Bar(x=merged["clave"], y=merged["consumo_real"],
                         name="Consumo Real", marker_color="#00a3ff"))
    fig.add_trace(go.Bar(x=merged["clave"], y=merged["proyeccion_pzs"],
                         name="Proyección", marker_color="#00d4aa", opacity=0.8))
    fig.add_trace(go.Scatter(x=merged["clave"], y=merged["max_piezas"],
                              name="Límite Máx", mode="lines+markers",
                              line=dict(color="#ff5c5c", dash="dot", width=2)))
    fig.update_layout(
        barmode="group", height=380,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9d8e3")),
        xaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
        yaxis=dict(tickfont=dict(color="#6a8fa5"), gridcolor="#1e3a4a"),
        margin=dict(t=20, b=10, l=10, r=10),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Desviación de precios ───────────────────────────────────────────────
    st.markdown('<div class="section-title">Desviación en Precio Promedio</div>', unsafe_allow_html=True)
    fig2 = px.bar(
        merged.sort_values("desv_precio", ascending=False),
        x="clave", y="desv_precio",
        color="desv_precio",
        color_continuous_scale=["#00d4aa","#3a5a6a","#ff5c5c"],
        labels={"desv_precio":"Desviación %", "clave":"Artículo"},
        title="Variación % del precio actual vs. precio histórico promedio",
    )
    fig2.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=300, margin=dict(t=40,b=10,l=10,r=10),
        font={"color":"#c9d8e3"},
        xaxis=dict(gridcolor="#1e3a4a"), yaxis=dict(gridcolor="#1e3a4a"),
        coloraxis_showscale=False,
    )
    fig2.add_hline(y=0, line_dash="dot", line_color="#6a8fa5")
    st.plotly_chart(fig2, use_container_width=True)

    # ── Tabla detallada ─────────────────────────────────────────────────────
    st.markdown('<div class="section-title">Tabla Detallada de Indicadores</div>', unsafe_allow_html=True)
    tabla = merged[[
        "clave","consumo_real","proyeccion_pzs","consumo_hist_pzs",
        "desv_pzs","desv_pct","precio_prom_actual","desv_precio",
        "importe_real","proyeccion_imp","desv_imp","vs_maximo","estado"
    ]].copy()
    tabla.columns = [
        "Clave","Real (pzs)","Proyección (pzs)","Hist. Prom (pzs)",
        "Desv. Pzs","Desv. %","Precio Actual","Desv. Precio %",
        "Gasto Real $","Proy. Gasto $","Desv. $ ","% vs Máx","Estado"
    ]
    st.dataframe(
        tabla.style.format({
            "Real (pzs)":"{:,.0f}", "Proyección (pzs)":"{:,.1f}",
            "Hist. Prom (pzs)":"{:,.1f}", "Desv. Pzs":"{:+,.1f}",
            "Desv. %":"{:+.1f}%", "Precio Actual":"${:,.2f}",
            "Desv. Precio %":"{:+.1f}%", "Gasto Real $":"${:,.0f}",
            "Proy. Gasto $":"${:,.0f}", "Desv. $ ":"{:+,.0f}",
            "% vs Máx":"{:.1f}%",
        }).applymap(
            lambda v: "background-color:#2d0a0a;color:#ff8080" if isinstance(v, str) and "CRÍTICO" in v
            else ("background-color:#2a1e00;color:#ffcc66" if isinstance(v, str) and "ALERTA" in v else ""),
            subset=["Estado"]
        ),
        use_container_width=True, height=400,
    )

    col_exp, _ = st.columns([1,4])
    with col_exp:
        st.download_button(
            "📥 Exportar indicadores",
            data=_excel_download(tabla,"indicadores_proyecciones.xlsx"),
            file_name="indicadores_proyecciones.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
