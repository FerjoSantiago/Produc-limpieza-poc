# 🧹 POC — Sistema de Control de Consumos · Productos de Limpieza

## Descripción
Prueba de concepto (POC) desarrollada en **Streamlit** para el control preventivo
y visibilidad centralizada de consumos y gastos de productos de limpieza,
con revisiones semanales y detección de desviaciones antes del cierre de inventario mensual.

---

## Módulos incluidos

| Módulo | Descripción |
|---|---|
| 🏠 Dashboard Principal | KPIs, resumen ejecutivo, gauge de avance del mes |
| 📦 Catálogo de Artículos | Carga/gestión de artículos y máximos/mínimos vía Excel |
| 📤 Carga SAP | Inventario semanal + histórico 6 meses (carga real o demo) |
| 📊 Indicadores y Proyecciones | Consumo diario, proyección, desviaciones en pzs y $ |
| 🚨 Alertas y Desviaciones | Mapa de calor, alertas críticas, detección de atípicos |
| 📈 Análisis Histórico | Líneas/barras 6 meses, comparación vs proyección actual |
| 📧 Notificaciones | Configuración de correos automáticos, vista previa, log |

---

## Instalación y ejecución

```bash
# 1. Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar la aplicación
streamlit run app.py
```

La aplicación se abrirá en `http://localhost:8501`

---

## Estructura del proyecto

```
limpieza_poc/
├── app.py                  # Punto de entrada y navegación
├── requirements.txt
├── README.md
├── pages/
│   ├── dashboard.py        # Dashboard principal
│   ├── catalogo.py         # Catálogo de artículos y límites
│   ├── carga_sap.py        # Carga de información SAP
│   ├── indicadores.py      # Indicadores y proyecciones
│   ├── alertas.py          # Alertas y desviaciones
│   ├── historico.py        # Análisis histórico
│   └── notificaciones.py   # Notificaciones por correo
└── utils/
    └── data_store.py       # Estado de sesión y datos sintéticos
```

---

## Notas de la POC
- **Datos sintéticos:** La POC genera datos demo automáticamente al iniciar.
  Los módulos de carga aceptan archivos Excel reales con las plantillas provistas.
- **Correos:** El módulo de notificaciones simula el envío. Para producción,
  integrar con SMTP corporativo o SendGrid.
- **Persistencia:** El estado de sesión es en memoria. Para producción,
  conectar a base de datos (PostgreSQL, SQL Server).
- **SAP:** Las cargas de inventario e histórico aceptan el formato de exportación
  estándar de SAP MM. Ajustar columnas según el layout real del cliente.
