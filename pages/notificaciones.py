"""pages/notificaciones.py – Configuración y simulación de notificaciones por correo."""
import streamlit as st
import pandas as pd
from datetime import datetime
from utils.data_store import init_state, calcular_proyecciones, calcular_promedio_historico


def show():
    init_state()
    ss = st.session_state

    st.markdown("""
    <div class="page-header">
        <h1>📧 Notificaciones Automáticas</h1>
        <p>Configuración de alertas por correo electrónico y registro de envíos</p>
        <span class="header-badge">AUTOMATIZACIÓN</span>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["⚙️ Configuración", "📋 Registro de Envíos"])

    with tab1:
        st.markdown('<div class="section-title">Parámetros de Notificación</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            emails = st.text_area(
                "Destinatarios (uno por línea)",
                value="gerencia@empresa.com\ncontrol@empresa.com",
                height=120,
            )
            umbral_pct = st.slider(
                "Umbral de desviación crítica (%)",
                min_value=5, max_value=50, value=20,
                help="Porcentaje mínimo de desviación sobre el máximo para generar alerta crítica.",
            )
        with c2:
            dias_anticip = st.number_input(
                "Días de anticipación para alerta",
                min_value=1, max_value=15, value=5,
                help="Cuántos días antes del cierre generar alerta preventiva.",
            )
            asunto = st.text_input(
                "Asunto del correo",
                value="[ALERTA] Desviaciones de consumo productos de limpieza",
            )
            incluir_adjunto = st.checkbox("Adjuntar reporte Excel", value=True)

        st.markdown('<div class="section-title" style="margin-top:1rem">Vista Previa del Correo</div>',
                    unsafe_allow_html=True)

        # Generar resumen de sucursales críticas
        proy = calcular_proyecciones(ss.consumo_mes_df, ss.fecha_corte)
        proy_agg = proy.groupby(["clave","sucursal"]).agg(
            proyeccion_pzs=("proyeccion_mes_pzs","sum"),
        ).reset_index()
        merged = proy_agg.merge(ss.limites_df, on="clave", how="left")
        merged["excede"] = merged["proyeccion_pzs"] > merged["max_piezas"]
        criticos = merged[merged["excede"]].groupby("sucursal").size().reset_index(name="n_articulos")
        criticos = criticos.sort_values("n_articulos", ascending=False)

        lista_sucs = "\n".join(
            f"  • {row['sucursal']}: {row['n_articulos']} artículo(s) sobre máximo"
            for _, row in criticos.head(10).iterrows()
        ) or "  • Sin sucursales críticas en este período."

        preview_html = f"""
        <div style="background:#f8f9fa;border:1px solid #dee2e6;border-radius:8px;padding:1.5rem;
                    font-family:Arial,sans-serif;font-size:0.88rem;color:#212529;margin-top:0.5rem">
            <div style="background:#0d2233;color:#00d4aa;padding:0.8rem 1rem;border-radius:6px;
                        font-family:monospace;font-size:0.85rem;margin-bottom:1rem">
                De: sistema@empresa.com &nbsp;|&nbsp; Para: {', '.join(emails.split()[:2])}...<br>
                Asunto: {asunto}
            </div>
            <p><b>Estimado equipo,</b></p>
            <p>Se ha completado la revisión semanal del sistema de control de consumos de
            <b>productos de limpieza</b> con fecha de corte <b>{ss.fecha_corte}</b>.</p>
            <p><b>Resumen de desviaciones críticas detectadas:</b></p>
            <ul>
                <li>Artículos con proyección sobre máximo: <b>{merged['excede'].sum()}</b></li>
                <li>Sucursales con al menos 1 alerta: <b>{len(criticos)}</b></li>
            </ul>
            <p><b>Sucursales con mayor número de artículos críticos:</b></p>
            <pre style="background:#eef;padding:0.5rem;border-radius:4px;font-size:0.82rem">{lista_sucs}</pre>
            <p>Acceda al sistema para ver el detalle completo y tomar acciones correctivas.</p>
            <p style="color:#666;font-size:0.8rem">— Sistema de Control Preventivo · Generado automáticamente</p>
        </div>"""
        st.markdown(preview_html, unsafe_allow_html=True)

        st.markdown('<div style="margin-top:1rem"></div>', unsafe_allow_html=True)
        col_send, col_test, _ = st.columns([1,1,4])
        with col_send:
            if st.button("📤 Simular envío", type="primary"):
                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                destinos = [e.strip() for e in emails.splitlines() if e.strip()]
                ss.notif_log.append({
                    "timestamp": ts,
                    "asunto": asunto,
                    "destinatarios": ", ".join(destinos),
                    "sucursales_criticas": len(criticos),
                    "estado": "✅ Enviado (simulación)",
                })
                st.success(f"✅ Notificación simulada enviada a {len(destinos)} destinatario(s). [{ts}]")
        with col_test:
            if st.button("🔔 Probar conexión SMTP"):
                st.warning("⚠️ SMTP no configurado en entorno POC. Integre con SendGrid / SMTP corporativo.")

    with tab2:
        st.markdown('<div class="section-title">Historial de Notificaciones Enviadas</div>',
                    unsafe_allow_html=True)
        if ss.notif_log:
            df_log = pd.DataFrame(ss.notif_log)
            st.dataframe(df_log, use_container_width=True)
        else:
            st.markdown("""
            <div class="alert-ok" style="margin-top:1rem">
                No hay notificaciones registradas aún. Usa el botón "Simular envío" para generar el primer registro.
            </div>""", unsafe_allow_html=True)

        st.markdown('<div class="section-title" style="margin-top:1.5rem">Reglas de Disparo Automático</div>',
                    unsafe_allow_html=True)
        st.markdown("""
        <div style="background:#0d2233;border:1px solid #1e3a4a;border-radius:10px;padding:1.2rem;font-size:0.85rem;color:#c9d8e3;">
        <table style="width:100%;border-collapse:collapse">
        <tr style="color:#00d4aa;font-family:monospace;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.1em">
            <th style="padding:0.4rem;text-align:left;border-bottom:1px solid #1e3a4a">Evento Disparador</th>
            <th style="padding:0.4rem;text-align:left;border-bottom:1px solid #1e3a4a">Condición</th>
            <th style="padding:0.4rem;text-align:left;border-bottom:1px solid #1e3a4a">Acción</th>
        </tr>
        <tr><td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Carga semanal de inventario</td>
            <td style="padding:0.4rem;border-bottom:1px solid #0a1a28">≥1 sucursal con alerta crítica</td>
            <td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Envío inmediato a todos los destinatarios</td></tr>
        <tr><td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Proyección supera máximo en >20%</td>
            <td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Por artículo / sucursal</td>
            <td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Alerta urgente con detalle de artículo</td></tr>
        <tr><td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Desviación de precio >10%</td>
            <td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Precio actual vs. histórico</td>
            <td style="padding:0.4rem;border-bottom:1px solid #0a1a28">Notificación de revisión de costos</td></tr>
        <tr><td style="padding:0.4rem">Cierre de mes en N días</td>
            <td style="padding:0.4rem">N = parámetro configurado</td>
            <td style="padding:0.4rem">Resumen preventivo antes de cierre</td></tr>
        </table>
        </div>""", unsafe_allow_html=True)
