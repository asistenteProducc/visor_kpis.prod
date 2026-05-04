import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
from etl_script import ProduccionETL

# ==========================================
# 0. CONFIGURACIÓN Y CSS (UI/UX)
# ==========================================
st.set_page_config(page_title="KPIs Producción", layout="wide")

st.markdown("""
    <style>
    /* 1. Fondo general y espaciado */
    [data-testid="block-container"] {
        padding-top: 1rem !important;
        background-color: #FFFFFF;
    }
    
    /* 2. Título principal: Arriba y a la izquierda */
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #0F172A;
        text-align: left;
        margin-bottom: 20px;
    }
    
    /* 3. Sidebar: "🔍 FILTROS" en blanco y fondo azul */
    [data-testid="stSidebar"] {
        background-color: #1E3A8A;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: white !important;
        font-weight: 700;
        font-size: 1.2rem;
    }
    [data-testid="stSidebar"] label {
        color: white !important;
    }
    
    /* 4. KPIs: Barra azul lateral y fondo gris suave */
    div[data-testid="metric-container"] {
        background-color: #F3F4F6 !important;
        border-left: 10px solid #1E3A8A !important;
        padding: 15px !important;
        border-radius: 8px !important;
        box-shadow: 2px 4px 10px rgba(0,0,0,0.05);
    }
    
    /* 5. Contenedores de Gráficos: Fondo gris y sombra */
    .stPlotlyChart {
        background-color: #F9FAFB !important;
        border-radius: 12px;
        padding: 10px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }

    /* 6. Botón Restablecer Filtros: Color azul vibrante fijo */
    div.stButton > button {
        background-color: #2563EB !important;
        color: white !important;
        border: none;
        font-weight: bold;
        width: 100%;
        margin-bottom: 10px;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 1. FUNCIONES DE FORMATO REGIONAL
# ==========================================
def fmt_puntos(x):
    """Miles: Punto (13.020)"""
    return "{:,.0f}".format(x).replace(",", ".")

def fmt_comas(x):
    """Miles: Punto / Decimal: Coma (1.234,50)"""
    return "{:,.2f}".format(x).replace(",", "X").replace(".", ",").replace("X", ".")

def get_semana_actual():
    hoy = datetime.now().date()
    lunes = hoy - timedelta(days=hoy.weekday())
    sabado = lunes + timedelta(days=5)
    return lunes, sabado

# ==========================================
# 2. CARGA DE DATOS (CON CACHÉ Y BOTÓN DE REFRESCO)
# ==========================================
@st.cache_data(ttl=300) # Se actualiza solo cada 5 minutos
def load_data():
    etl = ProduccionETL("1P1_Bt7QBpXAJ85Ctjl0w531CkO8rCqJNaLnnu0vpNoQ", "761561844")
    return etl.ejecutar_pipeline()

df_main_raw, df_mermas_raw, df_oc_raw = load_data()

# ==========================================
# 3. SIDEBAR: 🔍 FILTROS
# ==========================================
with st.sidebar:
    st.markdown("🔍 FILTROS")
    
    lunes, sabado = get_semana_actual()
    f_rango = st.date_input("📅 Fecha", value=(lunes, sabado), key="f_input", format="DD-MM-YYYY")
    
    df_temp = df_main_raw.copy()
    if len(f_rango) == 2:
        df_temp = df_temp[(df_temp['Fecha Registro'] >= f_rango[0]) & (df_temp['Fecha Registro'] <= f_rango[1])]

    area_sel = st.selectbox("📍 Área", ["Todas"] + sorted(df_temp['Área'].unique().tolist()))
    if area_sel != "Todas": df_temp = df_temp[df_temp['Área'] == area_sel]

    maq_sel = st.multiselect("⚙️ Máquina", sorted(df_temp['Máquina'].unique().tolist()))
    if maq_sel: df_temp = df_temp[df_temp['Máquina'].isin(maq_sel)]

    op_sel = st.multiselect("👤 Operador", sorted(df_temp['Operador'].unique().tolist()))
    if op_sel: df_temp = df_temp[df_temp['Operador'].isin(op_sel)]

    n_op_sel = st.multiselect("🔢 N° OP", sorted(df_temp['Número OP'].unique().tolist()))

    st.markdown("---")
    st.markdown("🏷️ **Filtros Mermas/Ocurrencias**")
    
    # Recopilar categorías de mermas y ocurrencias para el filtro combinado
    cat_m = df_mermas_raw['Categoría'].dropna().unique().tolist() if not df_mermas_raw.empty else []
    cat_o = df_oc_raw['Categoría'].dropna().unique().tolist() if not df_oc_raw.empty else []
    all_cats = sorted(list(set(cat_m + cat_o)))
    
    cat_sel = st.multiselect("Categoría", all_cats)
    
    # Filtrar subcategorías disponibles según la categoría seleccionada
    subcat_m = df_mermas_raw[df_mermas_raw['Categoría'].isin(cat_sel)]['Subcategoría'].dropna().unique().tolist() if cat_sel else df_mermas_raw['Subcategoría'].dropna().unique().tolist() if not df_mermas_raw.empty else []
    subcat_o = df_oc_raw[df_oc_raw['Categoría'].isin(cat_sel)]['Subcategoría'].dropna().unique().tolist() if cat_sel else df_oc_raw['Subcategoría'].dropna().unique().tolist() if not df_oc_raw.empty else []
    all_subcats = sorted(list(set(subcat_m + subcat_o)))

    subcat_sel = st.multiselect("Subcategoría", all_subcats)

    st.markdown("---")
    
    # Botón para limpiar filtros
    if st.button("↩️ Restablecer Filtros"):
        st.rerun()
        
    # Botón para saltarse los 5 minutos de espera y traer datos frescos de Google Sheets
    if st.button("🔄 Actualizar Datos"):
        st.cache_data.clear()
        st.rerun()

def apply_filters(df, is_detail_df=False):
    if df.empty: return df
    dff = df.copy()
    
    # Filtros generales (aplican a todas las tablas)
    if 'Fecha Registro' in dff.columns and len(f_rango) == 2:
        dff = dff[(dff['Fecha Registro'] >= f_rango[0]) & (dff['Fecha Registro'] <= f_rango[1])]
    if area_sel != "Todas" and 'Área' in dff.columns: dff = dff[dff['Área'] == area_sel]
    if maq_sel and 'Máquina' in dff.columns: dff = dff[dff['Máquina'].isin(maq_sel)]
    if op_sel and 'Operador' in dff.columns: dff = dff[dff['Operador'].isin(op_sel)]
    if n_op_sel and 'Número OP' in dff.columns: dff = dff[dff['Número OP'].isin(n_op_sel)]
    
    # Filtros específicos (SOLO aplican a Mermas y Ocurrencias)
    if is_detail_df:
        if cat_sel and 'Categoría' in dff.columns:
            dff = dff[dff['Categoría'].isin(cat_sel)]
        if subcat_sel and 'Subcategoría' in dff.columns:
            dff = dff[dff['Subcategoría'].isin(subcat_sel)]
            
    return dff

# Aplicamos False a la tabla madre (para no afectar totales de producción) y True a los detalles
df_main = apply_filters(df_main_raw, is_detail_df=False)
df_mermas = apply_filters(df_mermas_raw, is_detail_df=True)
df_oc = apply_filters(df_oc_raw, is_detail_df=True)

# ==========================================
# 4. CUERPO DEL REPORTE
# ==========================================
st.markdown("<div class='main-title'>SEGUIMIENTO PRODUCCIÓN - KPIS</div>", unsafe_allow_html=True)

# KPIs
k1, k2, k3, k4 = st.columns(4)
k1.metric("Cantidad Total", fmt_puntos(df_main['Cantidad'].sum()))
# CAMBIO: Ahora suma los valores reales detallados de mermas para cuadrar con la tabla
k2.metric("Merma Total (Kg)", fmt_comas(df_mermas['Valor'].sum()))
k3.metric("N° OPs", fmt_puntos(df_main['Número OP'].nunique()))
k4.metric("Ocurrencias (min)", fmt_puntos(df_oc['Valor'].sum() if not df_oc.empty else 0))

tabs = st.tabs(["📊 Vista General", "📉 Mermas", "⚠️ Ocurrencias"])

# --- TAB 1: VISTA GENERAL ---
with tabs[0]:
    c1, c2 = st.columns([2, 1])
    with c1:
        df_prog = df_main.copy()
        df_prog['Fecha Registro'] = pd.to_datetime(df_prog['Fecha Registro']).dt.date
        df_prog = df_prog.groupby('Fecha Registro')['Cantidad'].sum().reset_index()
        
        fig_prog = px.bar(df_prog, x='Fecha Registro', y='Cantidad', title="Seguimiento Producción", color_discrete_sequence=['#1E3A8A'])
        fig_prog.update_layout(template="plotly_white", separators=',.', yaxis_tickformat=",.0f", margin=dict(t=40, b=40))
        fig_prog.update_xaxes(tickformat="%d-%m-%Y") 
        st.plotly_chart(fig_prog, use_container_width=True)
    
    with c2:
        df_pie = df_main.groupby('Operador')['Cantidad'].sum().reset_index()
        fig_pie = px.pie(df_pie, values='Cantidad', names='Operador', title="Participación por Operador")
        fig_pie.update_traces(textinfo='percent')
        fig_pie.update_layout(legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.1), margin=dict(r=100))
        st.plotly_chart(fig_pie, use_container_width=True)

    st.markdown("### Detalle de Producción")
    cols_prod = ['Fecha Registro', 'Número OP', 'Área', 'Operador', 'Producto', 'Cliente', 'Máquina', 'Cantidad', 'Merma Total (Kg)', 'Hora Inicio', 'Hora Fin']
    
    df_main_view = df_main[cols_prod].copy()
    df_main_view['Fecha Registro'] = pd.to_datetime(df_main_view['Fecha Registro']).dt.strftime('%d-%m-%Y')
    
    st.dataframe(
        df_main_view.style.format({"Cantidad": fmt_puntos, "Merma Total (Kg)": fmt_comas}),
        use_container_width=True, hide_index=True
    )
    # Se mantiene la suma cruda de la hoja madre como referencia general
    st.info(f"Suma Cantidad: {fmt_puntos(df_main['Cantidad'].sum())} | Suma Merma Registro General: {fmt_comas(df_main['Merma Total (Kg)'].sum())}")

# --- TAB 2: MERMAS ---
with tabs[1]:
    m1, m2 = st.columns(2)
    with m1:
        df_par = df_mermas.groupby('Subcategoría')['Valor'].sum().reset_index().sort_values('Valor', ascending=False)
        if not df_par.empty:
            df_par['% Acumulado'] = (df_par['Valor'].cumsum() / df_par['Valor'].sum()) * 100
            fig_par = make_subplots(specs=[[{"secondary_y": True}]])
            fig_par.add_trace(go.Bar(x=df_par['Subcategoría'], y=df_par['Valor'], name="Kg", marker_color='#1E3A8A'), secondary_y=False)
            fig_par.add_trace(go.Scatter(x=df_par['Subcategoría'], y=df_par['% Acumulado'], name="% Acum", line=dict(color="#EF4444")), secondary_y=True)
            fig_par.update_layout(title="Pareto de Mermas", separators=',.', showlegend=True, margin=dict(r=100, b=100))
            fig_par.update_yaxes(range=[0, 105], secondary_y=True)
            st.plotly_chart(fig_par, use_container_width=True)

    with m2:
        if not df_mermas.empty:
            fig_sun = px.sunburst(df_mermas, path=['Categoría', 'Subcategoría'], values='Valor', title="Composición de Mermas")
            fig_sun.update_traces(textinfo="label+percent entry", hovertemplate='<b>%{label}</b><br>Valor: %{value:,.2f} Kg')
            fig_sun.update_layout(margin=dict(t=40, l=10, r=10, b=10))
            event_mermas = st.plotly_chart(fig_sun, use_container_width=True, on_select="rerun")
        else:
            event_mermas = None

    st.markdown("### Detalle de Mermas")
    df_m_view = df_mermas.drop(columns=['ID_Registro', 'Timestamp'], errors='ignore')
    
    if event_mermas and event_mermas.get("selection", {}).get("points"):
        selected_labels = [pt.get("label") for pt in event_mermas["selection"]["points"] if "label" in pt]
        if selected_labels:
            mask = df_m_view['Categoría'].isin(selected_labels) | df_m_view['Subcategoría'].isin(selected_labels)
            df_m_view = df_m_view[mask]
            
    if 'Fecha Registro' in df_m_view.columns:
        df_m_view['Fecha Registro'] = pd.to_datetime(df_m_view['Fecha Registro']).dt.strftime('%d-%m-%Y')

    st.dataframe(df_m_view.style.format({"Valor": fmt_comas}), use_container_width=True, hide_index=True)
    st.info(f"Total Mermas Detalladas: {fmt_comas(df_m_view['Valor'].sum())} Kg")

# --- TAB 3: OCURRENCIAS ---
with tabs[2]:
    if not df_oc.empty:
        o1, o2 = st.columns([1, 1])
        with o1:
            fig_sun_o = px.sunburst(df_oc, path=['Categoría', 'Subcategoría'], values='Valor', title="Distribución de Ocurrencias")
            fig_sun_o.update_traces(textinfo="label+percent entry", hovertemplate='<b>%{label}</b><br>Tiempo: %{value:,.0f} min')
            fig_sun_o.update_layout(margin=dict(t=40, l=10, r=10, b=10))
            event_oc = st.plotly_chart(fig_sun_o, use_container_width=True, on_select="rerun")
            
        with o2:
            df_h = df_oc.groupby(['Operador', 'Categoría'])['Valor'].sum().unstack(fill_value=0)
            fig_h = px.imshow(df_h, text_auto=True, title="Frecuencia: Operador vs Categoría", color_continuous_scale='Blues')
            st.plotly_chart(fig_h, use_container_width=True)
            
        st.markdown("### Detalle de Ocurrencias")
        df_o_view = df_oc.drop(columns=['ID_Registro', 'Timestamp'], errors='ignore')
        
        if event_oc and event_oc.get("selection", {}).get("points"):
            selected_labels = [pt.get("label") for pt in event_oc["selection"]["points"] if "label" in pt]
            if selected_labels:
                mask = df_o_view['Categoría'].isin(selected_labels) | df_o_view['Subcategoría'].isin(selected_labels)
                df_o_view = df_o_view[mask]
        
        if 'Fecha Registro' in df_o_view.columns:
            df_o_view['Fecha Registro'] = pd.to_datetime(df_o_view['Fecha Registro']).dt.strftime('%d-%m-%Y')

        st.dataframe(df_o_view.style.format({"Valor": fmt_puntos}), use_container_width=True, hide_index=True)
        st.info(f"Total Ocurrencias: {fmt_puntos(df_o_view['Valor'].sum())} min")
    else:
        st.warning("No hay datos de ocurrencias para los filtros aplicados.")