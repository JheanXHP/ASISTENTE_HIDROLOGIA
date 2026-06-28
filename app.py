import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Asistente Hidrológico de Élite", layout="wide")

st.title("🌊 Tutor Hidrológico Interactivo")
st.markdown("Esta versión incluye el desglose matemático explícito y las fórmulas aplicadas celda por celda.")

# --- ENTRADA DE PARÁMETROS GLOBALES ---
st.sidebar.header("⚙️ Datos Iniciales de la Cuenca")
area = st.sidebar.number_input("Área de la cuenca (km²)", value=53.379, format="%.3f")
flujo_base = st.sidebar.number_input("Flujo Base Constante (m³/s)", value=0.800, format="%.3f")
dt_min = 20  
dt_seg = dt_min * 60

st.sidebar.header("💧 Condición del Suelo (2021)")
sat_inicial = st.sidebar.number_input("Déficit de saturación inicial (mm)", value=0.600, format="%.3f")

tab1, tab2, tab3 = st.tabs([
    "📍 PASO 1: Calibración del HU (2020)", 
    "📍 PASO 2: Infiltración y Pérdidas (2021)", 
    "📍 PASO 3: Convolución y Volumen Total"
])

# --- PASO 1: HIDROGRAMA UNITARIO ---
with tab1:
    st.header("Paso 1: Obtención del Hidrograma Unitario (Datos 2020)")
    
    # Formulario de Ecuaciones del Paso 1
    st.markdown("### 🧮 Fórmulas Matemáticas Utilizadas:")
    st.latex(r"Q_{\text{directo}} = Q_{\text{total}} - Q_{\text{base}}")
    st.latex(r"V_{\text{ed}} = \sum \left( Q_{\text{directo}} \cdot \Delta t_{\text{segundos}} \right)")
    st.latex(r"h_e \text{ (mm)} = \frac{V_{\text{ed}} \text{ (m³)}}{\text{Área (km²)} \cdot 1,000,000} \cdot 1,000")
    st.latex(r"\text{Ordenada HU} = \frac{Q_{\text{directo}}}{h_e}")

    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Cuadro 1: Datos de Entrada")
        horas_2020 = [f"{h:02d}:{m:02d}" for h in range(8, 14) for m in (0, 20, 40)][:17]
        horas_2020 = horas_2020[:-1]
        q_2020_def = [1.5, 1.8, 2.6, 3.3, 4.4, 5.7, 7.5, 9.8, 9.6, 9.0, 8.1, 7.0, 5.7, 4.2, 3.0, 1.6]
        df_2020 = pd.DataFrame({"Hora": horas_2020, "Q Total (m³/s)": q_2020_def})
        df_input_2020 = st.data_editor(df_2020, num_rows="dynamic", key="df_2020_ed")

    with col2:
        Q_total = df_input_2020["Q Total (m³/s)"].to_numpy()
        Q_directo = np.maximum(0, Q_total - flujo_base)
        V_ed = np.sum(Q_directo) * dt_seg
        area_m2 = area * 1e6
        h_exceso = (V_ed / area_m2) * 1000
        HU = Q_directo / h_exceso if h_exceso > 0 else np.zeros_like(Q_directo)
        
        st.subheader("Resultados de la Calibración")
        st.metric("Volumen de Escorrentía Directa (Ved)", f"{V_ed:,.3f} m³")
        st.metric("Lluvia Efectiva (he)", f"{h_exceso:.3f} mm")
        
        # Desplegable de ejemplo manual para el alumno
        with st.expander("👀 Ver ejemplo analítico de cálculo para una celda (Fila 3 - 08:40)"):
            st.markdown(f"""
            * **Paso A (Separar Base):** $Q_{{\text{{directo}}}} = 2.6 - {flujo_base} = {2.6 - flujo_base:.3f} \\text{{ m³//s}}$
            * **Paso B (Aporte de volumen en 20min):** $V = {2.6 - flujo_base:.3f} \\cdot 1200\\text{{ s}} = {(2.6 - flujo_base)*1200:,.1f} \\text{{ m³}}$
            * **Paso C (Ordenada del HU):** $\\text{{HU}} = \\frac{{{2.6 - flujo_base:.3f}}}{{{h_exceso:.3f}}} = { (2.6 - flujo_base)/h_exceso:.3f} \\text{{ m³//s por mm}}$
            """)

        fig_hu = go.Figure()
        fig_hu.add_trace(go.Scatter(x=df_input_2020["Hora"], y=HU, mode='lines+markers', name='HU', line=dict(color='blue', width=3)))
        fig_hu.update_layout(title="Hidrograma Unitario Resultante", xaxis_title="Hora", yaxis_title="Caudal Unitario", height=300)
        st.plotly_chart(fig_hu, width='stretch')

# --- PASO 2: INFILTRACIÓN ---
with tab2:
    st.header("Paso 2: Análisis de Infiltración de la Tormenta 2021")
    
    st.markdown("### 🧮 Fórmulas del Modelo de Infiltración:")
    st.latex(r"T_0 = \left( \frac{\text{Saturación Inicial}}{0.152} \right)^{\frac{1}{0.459}}")
    st.latex(r"L_{\text{cum}}(t) = 0.152 \cdot (t + T_0)^{0.459}")
    st.latex(r"\Delta L_{\text{cum}} = L_{\text{cum}}(t_i) - L_{\text{cum}}(t_{i-1})")
    st.latex(r"\text{Lluvia Efectiva} = \max(0, \text{Lluvia Registrada} - \Delta L_{\text{cum}})")

    col3, col4 = st.columns([1, 2])
    
    with col3:
        st.subheader("Cuadro 2: Datos de Entrada")
        horas_2021 = ["08:00", "08:20", "08:40", "09:20", "09:40"]
        lluvia_2021_def = [0.00, 0.50, 1.00, 0.60, 0.30]
        df_2021 = pd.DataFrame({"Hora": horas_2021, "Lluvia (mm)": lluvia_2021_def})
        df_input_2021 = st.data_editor(df_2021, num_rows="dynamic", key="df_2021_ed")

    with col4:
        st.subheader("Tabla Resumen de Pérdidas")
        T0 = (sat_inicial / 0.152) ** (1 / 0.459)
        st.info(f"⏱️ **Tiempo equivalente calculado ($T_0$):** {T0:.3f} minutos.")
        
        tiempos = np.array([0, 20, 40, 80, 100]) 
        Lcum_list = []
        lluvia_efectiva = []
        lluvia_total_reg = df_input_2021["Lluvia (mm)"].to_numpy()
        
        for i, t in enumerate(tiempos):
            if t == 0:
                Lcum_t = sat_inicial
                P_efectiva = 0.0
            else:
                Lcum_t = 0.152 * ((t + T0) ** 0.459)
                delta_inf = Lcum_t - Lcum_list[i-1]
                P_efectiva = max(0.0, lluvia_total_reg[i] - delta_inf)
                
            Lcum_list.append(Lcum_t)
            lluvia_efectiva.append(P_efectiva)
            
        df_res_2021 = pd.DataFrame({
            "Hora": df_input_2021["Hora"],
            "Tiempo t (min)": tiempos,
            "Lluvia Obs (mm)": lluvia_total_reg,
            "Lcum (mm) [Fórmula]": np.round(Lcum_list, 3),
            "Lluvia Efectiva (mm) [Resta]": np.round(lluvia_efectiva, 3)
        })
        st.dataframe(df_res_2021, use_container_width=True)

        with st.expander("👀 Ver ejemplo analítico de infiltración (Fila 2 - 08:20, t=20 min)"):
            Lcum_20 = 0.152 * ((20 + T0) ** 0.459)
            delta_20 = Lcum_20 - sat_inicial
            st.markdown(f"""
            * **Lcum acumulada al minuto 20:** $0.152 \\cdot (20 + {T0:.3f})^{{0.459}} = {Lcum_20:.3f} \\text{{ mm}}$
            * **Infiltración en este bloque ($\Delta L$):** ${Lcum_20:.3f} - {sat_inicial:.3f} = {delta_20:.3f} \\text{{ mm}}$
            * **Lluvia Efectiva:** $\\text{{Lluvia}} - \\Delta L = 0.50 - {delta_20:.3f} = {max(0.0, 0.50 - delta_20):.3f} \\text{{ mm}}$
            """)

# --- PASO 3: CONVOLUCIÓN ---
with tab3:
    st.header("Paso 3: Convolución Hidrológica y Volumen Total")
    
    st.markdown("### 🧮 Concepto Matriz de Convolución:")
    st.latex(r"Q_{\text{total}}(t) = \sum \left( \text{Lluvia Efectiva}_i \cdot \text{HU}_{t - t_i} \right) + Q_{\text{base}}")

    P_ef = np.array(lluvia_efectiva)
    Q_directo_2021 = np.convolve(HU, P_ef)[:len(HU)] 
    Q_total_2021 = Q_directo_2021 + flujo_base
    V_total_2021 = np.sum(Q_total_2021) * dt_seg
    
    st.success(f"### 📦 RESULTADO FINAL DEL EXAMEN: \n **Volumen Total Generado = {V_total_2021:,.3f} m³**")
    
    df_salida_final = pd.DataFrame({
        "Hora": horas_2020,
        "HU (m³/s/mm)": np.round(HU, 3),
        "Q Directo 2021 (m³/s)": np.round(Q_directo_2021, 3),
        "Q Total Final (m³/s)": np.round(Q_total_2021, 3)
    })
    
    col5, col6 = st.columns([1, 2])
    with col5:
        st.subheader("Tabla del Hidrograma de Salida")
        st.dataframe(df_salida_final, use_container_width=True)
        
    with col6:
        fig_final = go.Figure()
        fig_final.add_trace(go.Scatter(x=horas_2020, y=Q_total_2021, mode='lines+markers', name='Hidrograma Total 2021', line=dict(color='green', width=3)))
        fig_final.add_trace(go.Scatter(x=horas_2020, y=[flujo_base]*len(HU), mode='lines', name='Flujo Base', line=dict(color='red', dash='dash')))
        fig_final.update_layout(title="Respuesta Hidrológica Definitiva (2021)", xaxis_title="Hora", yaxis_title="Caudal (m³/s)")
        st.plotly_chart(fig_final, width='stretch')
