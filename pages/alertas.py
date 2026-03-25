"""pages/alertas.py – Panel de alertas y detección de comportamiento atípico."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
import io
from utils.data_store import init_state, calcular_proyecciones, calcular_promedio_historico, get_dias_mes


def _excel_download(df, filename):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False)
    return buf.getvalue()


def _zscore_flag(series, threshold=2.0):
    mu, sigma = series.mean(), series.std()
    if sigma == 0:
        return pd.Series([False] * len(series), index=series.index)
    return ((series - mu).abs() / sigma) > threshold


def show():
    init_state()
    ss = st.session_state

    st.markdown("""
    <div class="page-header">
        <h1>🚨 Alertas y Desviaciones</h1>
        <p>Identificación automática de consumos fuera de parámetros y comportamientos atípicos</p>
        <span class="header-badge">CONTROL PREVENTIVO</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Cálculos base ───────────────────────────────────────────────────────
    proy = calcular_proyecciones(ss.consumo_mes_df, ss.fecha_corte)
    prom = calcular_promedio_historico(ss.historico_df)

    proy_agg = proy.groupby(["clave","region","zona","sucursal"]).agg(
        consumo_real=("consumo_piezas_mes","sum"),
        proyeccion_pzs=("proyeccion_mes_pzs","sum"),
        precio_actual=("precio_unitario","mean"),
        importe_real=("importe_mes","sum"),
        proyeccion_imp=("proyeccion_importe","sum"),
    ).reset_index()

    merged = proy_agg.merge(prom, on=["clave","region","zona","sucursal"], how="left")
    merged = merged.merge(ss.limites_df, on="clave", how="left")

    # Métricas de alerta
    merged["excede_maximo"]    = merged["proyeccion_pzs"] > merged["max_piezas"]
    merged["exceso_pzs"]       = (merged["proyeccion_pzs"] - merged["max_piezas"]).clip(lower=0)
    merged["desv_precio_pct"]  = ((merged["precio_actual"] / merged["precio_prom"]) - 1) * 100
    merged["desv_consumo_pct"] = ((merged["proyeccion_pzs"] / merged["consumo_prom_pzs"].replace(0,np.nan)) - 1) * 100

    # Z-score por artículo (consumo atípico)
    atipicos = []
    for clave, grp in merged.groupby("clave"):
        flags = _zscore_flag(grp["proyeccion_pzs"], threshold=1.8)
        atipicos.append(flags)
    if atipicos:
        merged["atipico"] = pd.concat(atipicos).reindex(merged.index).fillna(False)
    else:
        merged["atipico"] = False

    merged["nivel_alerta"] = "🟢 OK"
    merged.loc[merged["atipico"],                                 "nivel_alerta"] = "🟡 ATÍPICO"
    merged.loc[merged["desv_precio_pct"].abs() > 10,              "nivel_alerta"] = "🟡 PRECIO"
    merged.loc[merged["excede_maximo"],                           "nivel_alerta"] = "🟠 MÁXIMO"
    merged.loc[merged["excede_maximo"] & (merged["exceso_pzs"] > merged["max_piezas"]*0.25), "nivel_alerta"] = "🔴 CRÍTICO"

    # ── Resumen de alertas ──────────────────────────────────────────────────
    n_criticos  = (merged["nivel_alerta"] == "🔴 CRÍTICO").sum()
    n_maximo    = (merged["nivel_alerta"] == "🟠 MÁXIMO").sum()
    n_precio    = (merged["nivel_alerta"] == "🟡 PRECIO").sum()
    n_atipico   = (merged["nivel_alerta"] == "🟡 ATÍPICO").sum()
    n_ok        = (merged["nivel_alerta"] == "🟢 OK").sum()

    st.markdown('<div class="section-title">Resumen de Alertas</div>', unsafe_allow_html=True)
    a1, a2, a3, a4, a5 = st.columns(5)
    for col, label, val, cls in [
        (a1,"🔴 Críticos",   n_criticos, "alert-critical"),
        (a2,"🟠 Sobre Máx",  n_maximo,   "alert-warning"),
        (a3,"🟡 Precio",     n_precio,   "alert-warning"),
        (a4,"🟡 Atípicos",   n_atipico,  "alert-warning"),
        (a5,"🟢 Sin alerta", n_ok,       "alert-ok"),
    ]:
        with col:
            st.markdown(f'<div class="{cls}" style="text-align:center;padding:1rem"><div style="font-size:1.6rem;font-weight:700">{val}</div><div style="font-size:0.75rem;opacity:0.8">{label}</div></div>', unsafe_allow_html=True)

    # ── Mapa de calor: sucursales x artículos ───────────────────────────────
    st.markdown('<div class="section-title" style="margin-top:1.5rem">Mapa de Calor · % vs Máximo por Artículo/Sucursal</div>',
                unsafe_allow_html=True)

    # Pivot top 8 artículos × top 12 sucursales (para legibilidad)
    heat = merged[merged["max_piezas"] > 0].copy()
    heat["pct_vs_max"] = (heat["proyeccion_pzs"] / heat["max_piezas"] * 100).round(1)
    top_arts = heat.groupby("clave")["pct_vs_max"].mean().nlargest(8).index.tolist()
    top_sucs = heat.groupby("sucursal")["pct_vs_max"].mean().nlargest(12).index.tolist()
    heat_piv  = heat[heat["clave"].isin(top_arts) & heat["sucursal"].isin(top_sucs)]
    heat_piv  = heat_piv.groupby(["clave","sucursal"])["pct_vs_max"].mean().reset_index()
    heat_pivot = heat_piv.pivot(index="clave", columns="sucursal", values="pct_vs_max").fillna(0)

    fig_heat = go.Figure(go.Heatmap(
        z=heat_pivot.values,
        x=heat_pivot.columns.tolist(),
        y=heat_pivot.index.tolist(),
        colorscale=[[0,"#001f14"],[0.5,"#0d2233"],[0.8,"#7a3000"],[1,"#cc0000"]],
        zmin=0, zmax=150,
        text=heat_pivot.values.round(0),
        texttemplate="%{text}%",
        hovertemplate="Artículo: %{y}<br>Sucursal: %{x}<br>% vs Máx: %{z:.1f}%<extra></extra>",
    ))
    fig_heat.add_shape(type="line", x0=-0.5, x1=len(heat_pivot.columns)-0.5,
                        y0=-0.5, y1=len(heat_pivot.index)-0.5,
                        line=dict(color="rgba(0,0,0,0)"))
    fig_heat.update_layout(
        height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#c9d8e3"), margin=dict(t=10,b=10,l=10,r=10),
        xaxis=dict(tickfont=dict(size=9, color="#6a8fa5")),
        yaxis=dict(tickfont=dict(size=10, color="#c9d8e3")),
    )
    st.plotly_chart(fig_heat, use_container_width=True)
    st.caption("🔴 >120%  |  🟠 100-120%  |  🟡 80-100%  |  🟢 <80%")

    # ── Filtros y tabla detallada ───────────────────────────────────────────
    st.markdown('<div class="section-title" style="margin-top:1rem">Detalle de Alertas</div>', unsafe_allow_html=True)
    cf1, cf2 = st.columns(2)
    with cf1:
        nivel_opts = ["Todos","🔴 CRÍTICO","🟠 MÁXIMO","🟡 PRECIO","🟡 ATÍPICO","🟢 OK"]
        nivel_sel = st.selectbox("Filtrar por nivel", nivel_opts, key="alert_nivel")
    with cf2:
        reg_opts = ["Todas"] + sorted(merged["region"].dropna().unique().tolist())
        reg_sel  = st.selectbox("Región", reg_opts, key="alert_reg")

    df_tabla = merged.copy()
    if nivel_sel != "Todos": df_tabla = df_tabla[df_tabla["nivel_alerta"] == nivel_sel]
    if reg_sel   != "Todas": df_tabla = df_tabla[df_tabla["region"] == reg_sel]

    cols_show = ["clave","region","zona","sucursal","consumo_real","proyeccion_pzs",
                 "max_piezas","exceso_pzs","desv_consumo_pct","desv_precio_pct","nivel_alerta"]
    tabla = df_tabla[cols_show].copy()
    tabla.columns = ["Clave","Región","Zona","Sucursal","Real (pzs)","Proy (pzs)",
                     "Máx","Exceso Pzs","Desv. Consumo %","Desv. Precio %","Nivel"]

    st.dataframe(
        tabla.style.format({
            "Real (pzs)":"{:,.0f}","Proy (pzs)":"{:,.0f}","Exceso Pzs":"{:,.0f}",
            "Desv. Consumo %":"{:+.1f}%","Desv. Precio %":"{:+.1f}%",
        }).applymap(
            lambda v: "background-color:#2d0a0a" if isinstance(v,str) and "CRÍTICO" in v
            else ("background-color:#1f1000" if isinstance(v,str) and ("MÁXIMO" in v or "PRECIO" in v or "ATÍPICO" in v) else ""),
            subset=["Nivel"]
        ),
        use_container_width=True, height=400,
    )

    col_exp, _ = st.columns([1,4])
    with col_exp:
        st.download_button(
            "📥 Exportar alertas",
            data=_excel_download(tabla,"alertas_desviaciones.xlsx"),
            file_name="alertas_desviaciones.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
