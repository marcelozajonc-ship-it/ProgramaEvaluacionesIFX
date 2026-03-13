import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="IFX Performance Suite", layout="wide")

# --- LÓGICA DE NEGOCIO (ESCALABLE) ---
def calcular_nota_final(df):
    """Calcula la nota final basada en la evaluación del jefe y la ponderación."""
    # Convertimos a numérico por seguridad, manejando errores
    eval = pd.to_numeric(df['Nota_Evaluador'], errors='coerce').fillna(0)
    pond = pd.to_numeric(df['Ponderacion'], errors='coerce').fillna(0)
    df['Nota_Final'] = (eval * pond / 100).round(0).astype(int)
    return df

def formatear_fechas(df):
    """Asegura el formato de fecha DD/MM/AAAA."""
    for col in ['Fecha_Inicio', 'Fecha_Fin']:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col]).dt.strftime('%d/%m/%Y')
    return df

# --- CARGA DE DATOS ---
import os  # Agrega esta línea al inicio de tu código

def cargar_base():
    # Detecta la carpeta donde está guardado este archivo de Python
    ruta_actual = os.path.dirname(os.path.abspath(__file__))
    nombre_archivo = os.path.join(ruta_actual, "datos_consultores.xlsx")
    
    try:
        df = pd.read_excel(nombre_archivo)
        # Limpieza de datos: asegurar que las columnas numéricas no tengan errores
        cols_num = ['Nota_Consultor', 'Nota_Evaluador', 'Ponderacion', 'Nota_Final']
        for col in cols_num:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
        return df
    except FileNotFoundError:
        st.error(f"❌ No se encontró el archivo en: {nombre_archivo}")
        st.info("Asegúrate de que el Excel se llame exactamente 'datos_consultores.xlsx' y esté dentro de la carpeta ProgramaEvaluacionesIFX")
        return pd.DataFrame()

# --- INTERFAZ DE USUARIO ---
st.title("🚀 Gestión de Desempeño IFX")

df_master = cargar_base()

if not df_master.empty:
    # Sidebar: Selección de Usuario
    st.sidebar.header("Control de Acceso")
    rol = st.sidebar.radio("Rol Actual:", ["Evaluador/Gerente", "Consultor"])
    
    gerente_opt = df_master["Gerente"].unique()
    gerente_sel = st.sidebar.selectbox("Gerente de Práctica", gerente_opt)
    
    consultores_opt = df_master[df_master["Gerente"] == gerente_sel]["Consultor"].unique()
    consultor_sel = st.sidebar.selectbox("Consultor a Evaluar", consultores_opt)

    # Filtrar datos del consultor
    df_consultor = df_master[df_master["Consultor"] == consultor_sel].copy()

    # --- PANEL DE EDICIÓN ---
    st.subheader(f"Plan de Desarrollo Individual: {consultor_sel}")
    
    # Configuración de columnas para el editor
    config_columnas = {
        "Gerente": st.column_config.Column(disabled=True),
        "Consultor": st.column_config.Column(disabled=True),
        "Tipo": st.column_config.Column(disabled=True),
        "Nota_Final": st.column_config.Column("Nota Final (%)", disabled=True, help="Calculado: Evaluador * Ponderación"),
        "Nota_Consultor": st.column_config.NumberColumn("Autoeval (%)", min_value=0, max_value=100, format="%d%%"),
        "Nota_Evaluador": st.column_config.NumberColumn("Nota Jefe (%)", min_value=0, max_value=100, format="%d%%"),
        "Ponderacion": st.column_config.NumberColumn("Ponderación (%)", min_value=0, max_value=100, format="%d%%"),
    }

    # Bloqueo de celdas según el ROL
    if rol == "Consultor":
        for col in df_consultor.columns:
            if col != "Nota_Consultor":
                config_columnas[col] = st.column_config.Column(disabled=True)

    # El Editor Mágico
    df_editado = st.data_editor(
        df_consultor,
        column_config=config_columnas,
        use_container_width=True,
        num_rows="fixed", # Evita que borren filas de la estructura 6+6
        hide_index=True
    )

    # Botón de Procesado
    if st.button("💾 Procesar y Guardar Cambios"):
        # 1. Recalcular notas finales
        df_editado = calcular_nota_final(df_editado)
        
        # 2. Actualizar el master
        df_master.update(df_editado)
        
        # 3. Guardar
        df_master.to_excel("datos_consultores.xlsx", index=False)
        st.success("✅ Datos sincronizados. Nota Final recalculada.")
        st.rerun()

    # --- DASHBOARD DE RESULTADOS ---
    st.divider()
    c1, c2 = st.columns(2)
    
    with c1:
        st.markdown("### 📈 Cumplimiento Real")
        total_score = df_editado["Nota_Final"].sum()
        st.metric("Puntaje Total del Plan", f"{total_score}%", help="Suma de Notas Finales ponderadas")
        
        fig = px.bar(df_editado, x="Indicador", y=["Nota_Consultor", "Nota_Evaluador"],
                     barmode="group", title="Brecha de Percepción",
                     color_discrete_sequence=["#00d4ff", "#70ff00"])
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("### 📥 Reporte Oficial")
        csv = df_editado.to_csv(index=False).encode('utf-8')
        st.download_button("Descargar Resultados (CSV)", csv, f"IFX_{consultor_sel}.csv", "text/csv")