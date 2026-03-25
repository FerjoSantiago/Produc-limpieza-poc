"""pages/catalogo.py – Gestión de catálogo de artículos y límites."""
import streamlit as st
import pandas as pd
import io
from utils.data_store import init_state


def _excel_download(df: pd.DataFrame, filename: str) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False)
    return buf.getvalue()


def show():
    init_state()
    ss = st.session_state

    st.markdown("""
    <div class="page-header">
        <h1>📦 Catálogo de Artículos y Límites</h1>
        <p>Gestión del catálogo maestro y parámetros de máximos/mínimos por artículo</p>
        <span class="header-badge">GESTIÓN CORPORATIVA</span>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋 Artículos", "🎯 Máximos y Mínimos"])

    # ─── TAB 1: Artículos ─────────────────────────────────────────────────
    with tab1:
        st.markdown('<div class="section-title">Carga de Artículos vía Excel</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([2,1])
        with c1:
            uploaded = st.file_uploader(
                "Cargar archivo Excel de artículos",
                type=["xlsx","xls"],
                key="art_upload",
                help="El archivo debe contener columnas: clave, descripcion, unidad, proveedor"
            )
            if uploaded:
                try:
                    df_new = pd.read_excel(uploaded)
                    required = {"clave","descripcion","unidad","proveedor"}
                    if required.issubset(set(df_new.columns.str.lower())):
                        df_new.columns = df_new.columns.str.lower()
                        ss.articulos_df = df_new
                        st.success(f"✅ {len(df_new)} artículos cargados correctamente.")
                    else:
                        st.error(f"❌ El archivo debe contener las columnas: {required}")
                except Exception as e:
                    st.error(f"Error al leer el archivo: {e}")

        with c2:
            st.markdown("**Plantilla de ejemplo:**")
            plantilla = pd.DataFrame({
                "clave":["LIM-001","LIM-002"],
                "descripcion":["Detergente 5L","Cloro 10L"],
                "unidad":["Pieza","Pieza"],
                "proveedor":["CleanPro","HigienePlus"],
            })
            st.download_button(
                "⬇️ Descargar plantilla",
                data=_excel_download(plantilla, "plantilla_articulos.xlsx"),
                file_name="plantilla_articulos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        st.markdown('<div class="section-title" style="margin-top:1rem">Catálogo Actual</div>', unsafe_allow_html=True)

        # Búsqueda
        busq = st.text_input("🔍 Buscar artículo", placeholder="Clave o descripción...")
        df_vis = ss.articulos_df.copy()
        if busq:
            mask = df_vis.apply(lambda r: busq.lower() in str(r).lower(), axis=1)
            df_vis = df_vis[mask]

        # Editor inline
        edited = st.data_editor(
            df_vis,
            use_container_width=True,
            num_rows="dynamic",
            key="art_editor",
            column_config={
                "clave": st.column_config.TextColumn("Clave", width="small"),
                "descripcion": st.column_config.TextColumn("Descripción", width="large"),
                "unidad": st.column_config.SelectboxColumn("Unidad", options=["Pieza","Caja","Paquete","Litro"]),
                "proveedor": st.column_config.TextColumn("Proveedor"),
            }
        )

        col_s, col_d = st.columns([1,4])
        with col_s:
            if st.button("💾 Guardar cambios", key="save_arts"):
                ss.articulos_df = edited
                st.success("Catálogo actualizado.")
        with col_d:
            st.download_button(
                "📥 Exportar catálogo",
                data=_excel_download(ss.articulos_df, "catalogo_articulos.xlsx"),
                file_name="catalogo_articulos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

    # ─── TAB 2: Máximos y Mínimos ─────────────────────────────────────────
    with tab2:
        st.markdown('<div class="section-title">Carga de Máximos y Mínimos vía Excel</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([2,1])
        with c1:
            uploaded_lim = st.file_uploader(
                "Cargar archivo Excel de límites",
                type=["xlsx","xls"],
                key="lim_upload",
                help="Columnas requeridas: clave, min_piezas, max_piezas"
            )
            if uploaded_lim:
                try:
                    df_lim = pd.read_excel(uploaded_lim)
                    df_lim.columns = df_lim.columns.str.lower()
                    required = {"clave","min_piezas","max_piezas"}
                    if required.issubset(set(df_lim.columns)):
                        ss.limites_df = df_lim
                        st.success(f"✅ Límites para {len(df_lim)} artículos cargados.")
                    else:
                        st.error(f"❌ Se requieren columnas: {required}")
                except Exception as e:
                    st.error(f"Error: {e}")

        with c2:
            plantilla_lim = pd.DataFrame({
                "clave":["LIM-001","LIM-002"],
                "min_piezas":[10,5],
                "max_piezas":[80,40],
            })
            st.download_button(
                "⬇️ Descargar plantilla límites",
                data=_excel_download(plantilla_lim,"plantilla_limites.xlsx"),
                file_name="plantilla_limites.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        st.markdown('<div class="section-title" style="margin-top:1rem">Catálogo de Límites</div>', unsafe_allow_html=True)

        # Merge para contexto
        lim_full = ss.limites_df.merge(
            ss.articulos_df[["clave","descripcion"]], on="clave", how="left"
        )
        edited_lim = st.data_editor(
            lim_full,
            use_container_width=True,
            num_rows="dynamic",
            key="lim_editor",
            column_config={
                "clave": st.column_config.TextColumn("Clave", width="small"),
                "descripcion": st.column_config.TextColumn("Descripción", width="large", disabled=True),
                "min_piezas": st.column_config.NumberColumn("Mínimo (pzs)", min_value=0, step=1),
                "max_piezas": st.column_config.NumberColumn("Máximo (pzs)", min_value=0, step=1),
            }
        )

        # Validación mín < máx
        invalidos = edited_lim[edited_lim["min_piezas"] >= edited_lim["max_piezas"]]
        if not invalidos.empty:
            st.warning(f"⚠️ {len(invalidos)} artículo(s) con mínimo ≥ máximo. Revisa antes de guardar.")

        col_s2, col_d2 = st.columns([1,4])
        with col_s2:
            if st.button("💾 Guardar límites", key="save_lims"):
                if invalidos.empty:
                    ss.limites_df = edited_lim[["clave","min_piezas","max_piezas"]]
                    st.success("Límites actualizados correctamente.")
                else:
                    st.error("Corrige los errores antes de guardar.")
        with col_d2:
            st.download_button(
                "📥 Exportar límites",
                data=_excel_download(ss.limites_df,"limites_articulos.xlsx"),
                file_name="limites_articulos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
