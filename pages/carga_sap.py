"""pages/carga_sap.py – Carga de inventario semanal e histórico SAP."""
import streamlit as st
import pandas as pd
import io
from datetime import date
from utils.data_store import init_state, _make_inventario_semana, _make_consumo_mes_curso, _make_historico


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
        <h1>📤 Carga de Información SAP</h1>
        <p>Importación de inventario semanal y consumos históricos desde SAP</p>
        <span class="header-badge">ACTUALIZACIÓN SEMANAL</span>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📦 Inventario Semanal", "📜 Histórico de Consumos (6 meses)"])

    # ─── TAB 1: Inventario semanal ────────────────────────────────────────
    with tab1:
        st.markdown('<div class="section-title">Parámetros de Carga</div>', unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            fecha_corte = st.date_input(
                "📅 Fecha de Corte (obligatoria)",
                value=ss.fecha_corte,
                help="Fecha a la que corresponde el inventario. Se usará para calcular proyecciones del mes.",
                key="inv_fecha"
            )
        with c2:
            st.markdown(f"""
            <div style="background:#0d2233;border:1px solid #1e3a4a;border-radius:8px;padding:1rem;margin-top:1.6rem">
                <div style="font-size:0.72rem;color:#6a8fa5;text-transform:uppercase;letter-spacing:0.1em">Fecha de corte activa</div>
                <div style="font-size:1.2rem;color:#00d4aa;font-family:'Space Mono',monospace;margin-top:0.3rem">{ss.fecha_corte}</div>
            </div>""", unsafe_allow_html=True)

        st.markdown('<div class="section-title" style="margin-top:1rem">Cargar Archivo</div>', unsafe_allow_html=True)

        colup, coldl = st.columns([2,1])
        with coldl:
            plantilla = pd.DataFrame({
                "clave":["LIM-001"],"descripcion":["Detergente 5L"],
                "region":["Norte"],"zona":["NTE-1"],"sucursal":["NTE-1-S01"],
                "existencias":[25],"precio_unitario":[245.0],"valor_inventario":[6125.0],
            })
            st.download_button(
                "⬇️ Plantilla inventario",
                data=_excel_download(plantilla,"plantilla_inventario.xlsx"),
                file_name="plantilla_inventario.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        with colup:
            uploaded_inv = st.file_uploader(
                "Archivo de inventario SAP (.xlsx)",
                type=["xlsx","xls"],
                key="inv_upload",
            )

        if uploaded_inv:
            try:
                df_inv = pd.read_excel(uploaded_inv)
                df_inv.columns = df_inv.columns.str.lower()
                required = {"clave","existencias","precio_unitario"}
                if required.issubset(set(df_inv.columns)):
                    df_inv["fecha_corte"] = fecha_corte
                    ss.inventario_df  = df_inv
                    ss.fecha_corte    = fecha_corte
                    ss.consumo_mes_df = _make_consumo_mes_curso(fecha_corte)
                    st.success(f"✅ Inventario cargado: {len(df_inv)} registros. Fecha de corte: {fecha_corte}")
                else:
                    st.error(f"Faltan columnas: {required - set(df_inv.columns)}")
            except Exception as e:
                st.error(f"Error: {e}")

        # Demo: simular carga con datos sintéticos
        st.markdown("---")
        st.info("🔬 **Modo demo:** Puedes simular una carga con datos sintéticos sin necesidad de un archivo real.")
        if st.button("🔄 Simular carga de inventario (demo)", key="sim_inv"):
            ss.fecha_corte    = fecha_corte
            ss.inventario_df  = _make_inventario_semana(fecha_corte)
            ss.consumo_mes_df = _make_consumo_mes_curso(fecha_corte)
            st.success(f"✅ Inventario simulado cargado para fecha {fecha_corte}.")

        st.markdown('<div class="section-title" style="margin-top:1rem">Vista Previa del Inventario Actual</div>', unsafe_allow_html=True)

        # Filtros rápidos
        fc1, fc2 = st.columns(2)
        inv = ss.inventario_df.copy()
        with fc1:
            regiones = ["Todas"] + sorted(inv["region"].dropna().unique().tolist())
            reg_sel = st.selectbox("Región", regiones, key="inv_reg")
        with fc2:
            if reg_sel != "Todas":
                inv = inv[inv["region"] == reg_sel]
            zonas = ["Todas"] + sorted(inv["zona"].dropna().unique().tolist())
            zon_sel = st.selectbox("Zona", zonas, key="inv_zon")
        if zon_sel != "Todas":
            inv = inv[inv["zona"] == zon_sel]

        st.dataframe(inv.style.format({
            "precio_unitario":"${:,.2f}","valor_inventario":"${:,.2f}","existencias":"{:,.0f}"
        }), use_container_width=True, height=300)

        col_exp, _ = st.columns([1,4])
        with col_exp:
            st.download_button(
                "📥 Exportar inventario",
                data=_excel_download(inv,"inventario_filtrado.xlsx"),
                file_name="inventario_filtrado.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

    # ─── TAB 2: Histórico ─────────────────────────────────────────────────
    with tab2:
        st.markdown('<div class="section-title">Carga de Histórico de Consumos (últimos 6 meses)</div>', unsafe_allow_html=True)
        st.info("El archivo debe contener el histórico de descargas/consumos de los últimos 6 meses. Al cargarlo se actualizará automáticamente el análisis de tendencias.")

        colup2, coldl2 = st.columns([2,1])
        with coldl2:
            plantilla_h = pd.DataFrame({
                "periodo":["2024-09","2024-09"],"clave":["LIM-001","LIM-002"],
                "descripcion":["Detergente 5L","Cloro 10L"],
                "region":["Norte","Norte"],"zona":["NTE-1","NTE-1"],"sucursal":["NTE-1-S01","NTE-1-S01"],
                "consumo_piezas":[18,12],"precio_unitario":[245.0,189.0],"importe":[4410.0,2268.0],
            })
            st.download_button(
                "⬇️ Plantilla histórico",
                data=_excel_download(plantilla_h,"plantilla_historico.xlsx"),
                file_name="plantilla_historico.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        with colup2:
            uploaded_hist = st.file_uploader("Archivo histórico SAP (.xlsx)", type=["xlsx","xls"], key="hist_upload")

        if uploaded_hist:
            try:
                df_h = pd.read_excel(uploaded_hist)
                df_h.columns = df_h.columns.str.lower()
                ss.historico_df = df_h
                st.success(f"✅ Histórico cargado: {len(df_h)} registros.")
            except Exception as e:
                st.error(f"Error: {e}")

        if st.button("🔄 Regenerar histórico demo", key="sim_hist"):
            ss.historico_df = _make_historico()
            st.success("Histórico demo regenerado.")

        st.markdown('<div class="section-title" style="margin-top:1rem">Resumen del Histórico</div>', unsafe_allow_html=True)
        hist = ss.historico_df
        resumen = hist.groupby("periodo").agg(
            consumo_total=("consumo_piezas","sum"),
            importe_total=("importe","sum"),
            articulos=("clave","nunique"),
        ).reset_index().sort_values("periodo")
        st.dataframe(resumen.style.format({
            "consumo_total":"{:,.0f}","importe_total":"${:,.0f}"
        }), use_container_width=True, height=250)

        col_exp2, _ = st.columns([1,4])
        with col_exp2:
            st.download_button(
                "📥 Exportar histórico",
                data=_excel_download(hist,"historico_consumos.xlsx"),
                file_name="historico_consumos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
