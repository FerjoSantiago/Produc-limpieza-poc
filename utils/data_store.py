"""
utils/data_store.py
Gestión centralizada del estado de sesión y datos de la POC.
"""
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
import random

# ─────────────────────────────────────────────────────────────────────────────
# Seed para reproducibilidad
# ─────────────────────────────────────────────────────────────────────────────
SEED = 42
rng = np.random.default_rng(SEED)

REGIONES  = ["Norte", "Sur", "Centro", "Occidente"]
ZONAS     = {"Norte": ["NTE-1","NTE-2"], "Sur": ["SUR-1","SUR-2"],
             "Centro": ["CEN-1","CEN-2"], "Occidente": ["OCC-1","OCC-2"]}
SUCURSALES = {z: [f"{z}-S{i:02d}" for i in range(1, 4)]
              for zlist in ZONAS.values() for z in zlist}

ARTICULOS = [
    {"clave":"LIM-001","descripcion":"Detergente multiusos 5L",    "unidad":"Pieza","proveedor":"CleanPro"},
    {"clave":"LIM-002","descripcion":"Cloro concentrado 10L",       "unidad":"Pieza","proveedor":"HigienePlus"},
    {"clave":"LIM-003","descripcion":"Desinfectante spray 1L",      "unidad":"Pieza","proveedor":"CleanPro"},
    {"clave":"LIM-004","descripcion":"Jabón líquido dispensador 5L","unidad":"Pieza","proveedor":"SanMax"},
    {"clave":"LIM-005","descripcion":"Papel higiénico 200m (rollo)","unidad":"Caja", "proveedor":"PapelMex"},
    {"clave":"LIM-006","descripcion":"Toallas de papel industrial", "unidad":"Caja", "proveedor":"PapelMex"},
    {"clave":"LIM-007","descripcion":"Bolsas de basura 60L (100pz)","unidad":"Paquete","proveedor":"PolyBag"},
    {"clave":"LIM-008","descripcion":"Guantes nitrilo M (100pz)",   "unidad":"Caja", "proveedor":"SafeHand"},
    {"clave":"LIM-009","descripcion":"Escoba industrial",           "unidad":"Pieza","proveedor":"UtilMax"},
    {"clave":"LIM-010","descripcion":"Trapeador algodón premium",   "unidad":"Pieza","proveedor":"UtilMax"},
]

LIMITES = {
    "LIM-001": {"min":10,"max":80},  "LIM-002": {"min":5,"max":40},
    "LIM-003": {"min":20,"max":120}, "LIM-004": {"min":8,"max":60},
    "LIM-005": {"min":5,"max":30},   "LIM-006": {"min":5,"max":25},
    "LIM-007": {"min":10,"max":50},  "LIM-008": {"min":4,"max":20},
    "LIM-009": {"min":2,"max":10},   "LIM-010": {"min":2,"max":10},
}

PRECIOS_BASE = {
    "LIM-001":245.0,"LIM-002":189.0,"LIM-003":78.0,"LIM-004":320.0,
    "LIM-005":410.0,"LIM-006":380.0,"LIM-007":155.0,"LIM-008":290.0,
    "LIM-009":95.0, "LIM-010":110.0,
}

# ─────────────────────────────────────────────────────────────────────────────
# Generadores de datos sintéticos
# ─────────────────────────────────────────────────────────────────────────────

def _make_historico() -> pd.DataFrame:
    """Genera 6 meses de histórico de consumos por artículo / sucursal."""
    rows = []
    today = date.today()
    all_sucursales = [s for zlist in SUCURSALES.values() for s in zlist]
    for art in ARTICULOS:
        clave = art["clave"]
        base_cons = rng.integers(5, 30)
        for m in range(6, 0, -1):
            periodo = (today.replace(day=1) - pd.DateOffset(months=m)).strftime("%Y-%m")
            for suc in all_sucursales:
                # Región/Zona lookup
                region, zona = None, None
                for r, zlist in ZONAS.items():
                    for z in zlist:
                        if suc.startswith(z):
                            region, zona = r, z
                consumo = max(0, int(rng.normal(base_cons, base_cons * 0.2)))
                precio  = PRECIOS_BASE[clave] * rng.uniform(0.95, 1.05)
                rows.append({
                    "periodo":periodo, "clave":clave,
                    "descripcion":art["descripcion"],
                    "region":region, "zona":zona, "sucursal":suc,
                    "consumo_piezas":consumo,
                    "precio_unitario":round(precio,2),
                    "importe":round(consumo*precio,2),
                })
    return pd.DataFrame(rows)


def _make_inventario_semana(fecha_corte: date) -> pd.DataFrame:
    """Genera un inventario semanal sintético."""
    all_sucursales = [s for zlist in SUCURSALES.values() for s in zlist]
    rows = []
    for art in ARTICULOS:
        clave = art["clave"]
        for suc in all_sucursales:
            region, zona = None, None
            for r, zlist in ZONAS.items():
                for z in zlist:
                    if suc.startswith(z):
                        region, zona = r, z
            existencias = rng.integers(2, 50)
            precio = PRECIOS_BASE[clave] * rng.uniform(0.95, 1.08)
            rows.append({
                "fecha_corte": fecha_corte,
                "clave": clave, "descripcion": art["descripcion"],
                "region": region, "zona": zona, "sucursal": suc,
                "existencias": int(existencias),
                "precio_unitario": round(precio, 2),
                "valor_inventario": round(existencias * precio, 2),
            })
    return pd.DataFrame(rows)


def _make_consumo_mes_curso(fecha_corte: date) -> pd.DataFrame:
    """Genera consumo del mes en curso hasta la fecha de corte."""
    all_sucursales = [s for zlist in SUCURSALES.values() for s in zlist]
    rows = []
    dia_corte = fecha_corte.day
    for art in ARTICULOS:
        clave = art["clave"]
        for suc in all_sucursales:
            region, zona = None, None
            for r, zlist in ZONAS.items():
                for z in zlist:
                    if suc.startswith(z):
                        region, zona = r, z
            consumo_real = max(0, int(rng.normal(dia_corte * 0.8, 3)))
            precio = PRECIOS_BASE[clave] * rng.uniform(0.95, 1.05)
            rows.append({
                "clave": clave, "descripcion": art["descripcion"],
                "region": region, "zona": zona, "sucursal": suc,
                "consumo_piezas_mes": consumo_real,
                "precio_unitario": round(precio, 2),
                "importe_mes": round(consumo_real * precio, 2),
                "dias_transcurridos": dia_corte,
            })
    return pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────────────────────
# Inicialización del estado
# ─────────────────────────────────────────────────────────────────────────────

def init_state():
    if "initialized" not in st.session_state:
        st.session_state.initialized = True
        st.session_state.articulos_df   = pd.DataFrame(ARTICULOS)
        st.session_state.limites_df     = pd.DataFrame([
            {"clave":k, "min_piezas":v["min"], "max_piezas":v["max"]}
            for k, v in LIMITES.items()
        ])
        st.session_state.historico_df   = _make_historico()
        fecha_demo = date.today().replace(day=18)
        st.session_state.fecha_corte    = fecha_demo
        st.session_state.inventario_df  = _make_inventario_semana(fecha_demo)
        st.session_state.consumo_mes_df = _make_consumo_mes_curso(fecha_demo)
        st.session_state.notif_log      = []


def get_dias_mes(fecha: date) -> tuple[int, int]:
    """Regresa (dias_transcurridos, dias_restantes) del mes."""
    import calendar
    total = calendar.monthrange(fecha.year, fecha.month)[1]
    return fecha.day, total - fecha.day


def calcular_proyecciones(consumo_df: pd.DataFrame, fecha_corte: date) -> pd.DataFrame:
    """Agrega columnas de proyección y desviación."""
    dias_trans, dias_rest = get_dias_mes(fecha_corte)
    dias_total = dias_trans + dias_rest
    df = consumo_df.copy()
    df["consumo_diario"]     = df["consumo_piezas_mes"] / dias_trans
    df["proyeccion_mes_pzs"] = (df["consumo_diario"] * dias_total).round(1)
    df["proyeccion_importe"] = (df["proyeccion_mes_pzs"] * df["precio_unitario"]).round(2)
    return df


def calcular_promedio_historico(historico_df: pd.DataFrame) -> pd.DataFrame:
    """Promedio mensual de consumo por clave/sucursal (últimos 6 meses)."""
    grp = historico_df.groupby(["clave","region","zona","sucursal"]).agg(
        consumo_prom_pzs=("consumo_piezas",  "mean"),
        precio_prom=("precio_unitario", "mean"),
    ).reset_index()
    grp["importe_prom"] = (grp["consumo_prom_pzs"] * grp["precio_prom"]).round(2)
    return grp
