import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import seaborn as sns
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import warnings
import os
warnings.filterwarnings('ignore')

# Configuração da página
st.set_page_config(
    page_title="Climate x Business Analytics",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para melhor aparência
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .stMetric {
        background-color: white;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    div[data-testid="metric-container"] {
        background-color: white;
        border: 1px solid #e0e0e0;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        margin: 0.5rem 0;
    }
    .insight-box {
        background-color: #e8f4fd;
        border-left: 4px solid #1f77b4;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 0.25rem;
    }
    </style>
""", unsafe_allow_html=True)

# Função para carregar dados reais dos CSVs
@st.cache_data
def load_datasets():
    """Carrega os datasets disponíveis na pasta datasets"""
    datasets = {}
    datasets_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'datasets')
    
    if os.path.exists(datasets_path):
        for file in os.listdir(datasets_path):
            if file.endswith('.csv'):
                try:
                    file_path = os.path.join(datasets_path, file)
                    df = pd.read_csv(file_path)
                    
                    # Converter coluna de data
                    df['data'] = pd.to_datetime(df['data'])
                    
                    # Renomear coluna valores para valor para compatibilidade
                    if 'valores' in df.columns:
                        df = df.rename(columns={'valores': 'valor'})
                    
                    # Filtrar apenas dados com valores não nulos
                    df = df.dropna(subset=['valor'])
                    
                    datasets[file] = df
                    
                except Exception as e:
                    st.error(f"Erro ao carregar {file}: {str(e)}")
    
    return datasets

# Função para calcular métricas de impacto
def calculate_climate_impact(df):
    impacts = {}
    
    # Impacto da chuva forte
    df['chuva_forte'] = df['precipitacao_total'] > 50
    if df['chuva_forte'].any():
        normal_rain = df[~df['chuva_forte']]['valor'].mean()
        heavy_rain = df[df['chuva_forte']]['valor'].mean()
        impacts['chuva_forte'] = ((heavy_rain - normal_rain) / normal_rain) * 100
    else:
        impacts['chuva_forte'] = 0
    
    # Impacto do calor extremo
    df['calor_extremo'] = df['temp_max'] > 35
    if df['calor_extremo'].any():
        normal_temp = df[~df['calor_extremo']]['valor'].mean()
        extreme_heat = df[df['calor_extremo']]['valor'].mean()
        impacts['calor_extremo'] = ((extreme_heat - normal_temp) / normal_temp) * 100
    else:
        impacts['calor_extremo'] = 0
    
    # Impacto do vento forte
    df['vento_forte'] = df['vento_raj_max'] > 40
    if df['vento_forte'].any():
        normal_wind = df[~df['vento_forte']]['valor'].mean()
        strong_wind = df[df['vento_forte']]['valor'].mean()
        impacts['vento_forte'] = ((strong_wind - normal_wind) / normal_wind) * 100
    else:
        impacts['vento_forte'] = 0
    
    return impacts, df

# Função para gerar insights automáticos
def generate_insights(df, impacts):
    insights = []
    
    # Insight sobre chuva
    if impacts['chuva_forte'] != 0:
        direction = "queda" if impacts['chuva_forte'] < 0 else "aumento"
        insights.append(f"🌧️ Dias com chuva acima de 50mm tiveram em média {direction} de {abs(impacts['chuva_forte']):.1f}% no valor.")
    
    # Insight sobre temperatura
    if impacts['calor_extremo'] != 0:
        direction = "reduziram" if impacts['calor_extremo'] < 0 else "aumentaram"
        insights.append(f"🌡️ Temperaturas acima de 35°C {direction} o valor em {abs(impacts['calor_extremo']):.1f}% em média.")
    
    # Correlação mais forte
    climate_vars = ['temp_media', 'precipitacao_total', 'umid_mediana', 'rad_mediana', 'vento_vel_media']
    correlations = {}
    for var in climate_vars:
        if var in df.columns:
            correlations[var] = abs(df[['valor', var]].corr().iloc[0, 1])
    
    if correlations:
        most_correlated = max(correlations, key=correlations.get)
        var_names = {
            'temp_media': 'temperatura média',
            'precipitacao_total': 'precipitação',
            'umid_mediana': 'umidade',
            'rad_mediana': 'radiação solar',
            'vento_vel_media': 'velocidade do vento'
        }
        insights.append(f"🔗 A variável climática mais correlacionada com o valor foi {var_names[most_correlated]} (r={correlations[most_correlated]:.3f}).")
    
    return insights

# Carregar dados
datasets = load_datasets()

# Sidebar para seleção de dataset
st.sidebar.header("📊 Seleção de Dataset")

if datasets:
    dataset_names = list(datasets.keys())
    selected_dataset = st.sidebar.selectbox(
        "Escolha o dataset:",
        options=dataset_names,
        index=0
    )
    df = datasets[selected_dataset]
    
    st.sidebar.success(f"✅ Dataset carregado: {selected_dataset}")
    st.sidebar.info(f"📈 Registros: {len(df):,}")
    st.sidebar.info(f"📅 Período: {df['data'].min().strftime('%d/%m/%Y')} a {df['data'].max().strftime('%d/%m/%Y')}")
else:
    st.error("❌ Nenhum dataset encontrado na pasta datasets/")
    st.stop()

# Título principal
st.markdown("<h1 style='text-align: center; color: #1f77b4;'>🌡️ Climate x Business Analytics</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; font-size: 18px;'>Análise do Impacto Climático no Desempenho do Negócio</p>", unsafe_allow_html=True)

# Sidebar para filtros
st.sidebar.header("⚙️ Configurações e Filtros")

# Filtro de datas
date_range = st.sidebar.date_input(
    "Período de Análise",
    value=(df['data'].min(), df['data'].max()),
    min_value=df['data'].min(),
    max_value=df['data'].max(),
    format="DD/MM/YYYY"
)

# Aplicar filtro de datas
if len(date_range) == 2:
    mask = (df['data'] >= pd.Timestamp(date_range[0])) & (df['data'] <= pd.Timestamp(date_range[1]))
    df_filtered = df.loc[mask].copy()
else:
    df_filtered = df.copy()

# Calcular impactos
impacts, df_filtered = calculate_climate_impact(df_filtered)

# Tab layout
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Visão Geral", 
    "📈 Análise Temporal", 
    "🔍 Correlações", 
    "💰 Impactos do Clima",
    "🎯 Exploração Interativa",
    "📄 Exportar Relatório"
])

# TAB 1: VISÃO GERAL
with tab1:
    st.header("Dashboard Overview")
    
    # KPIs principais
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        valor_total = df_filtered['valor'].sum()
        st.metric(
            label="💰 Valor Total",
            value=f"R$ {valor_total/1e6:.2f}M",
            delta=f"{((valor_total/len(df_filtered))/(df['valor'].mean())-1)*100:.1f}% vs média histórica"
        )
    
    with col2:
        valor_medio = df_filtered['valor'].mean()
        st.metric(
            label="📊 Valor Médio Diário",
            value=f"R$ {valor_medio/1e3:.1f}K",
            delta=f"{((valor_medio/df['valor'].mean())-1)*100:.1f}% vs histórico"
        )
    
    with col3:
        # Calcular YoY
        current_year = df_filtered['data'].dt.year.max()
        if current_year > df_filtered['data'].dt.year.min():
            current_year_value = df_filtered[df_filtered['data'].dt.year == current_year]['valor'].sum()
            previous_year_value = df_filtered[df_filtered['data'].dt.year == current_year-1]['valor'].sum()
            yoy = ((current_year_value/previous_year_value) - 1) * 100 if previous_year_value > 0 else 0
        else:
            yoy = 0
        
        st.metric(
            label="📈 Variação Ano a Ano",
            value=f"{yoy:.1f}%",
            delta=f"{'Crescimento' if yoy > 0 else 'Queda'}"
        )
    
    with col4:
        # Impacto de eventos extremos
        eventos_extremos = (df_filtered['chuva_forte'].sum() + 
                           df_filtered['calor_extremo'].sum() + 
                           df_filtered['vento_forte'].sum())
        st.metric(
            label="⚠️ Eventos Extremos",
            value=f"{eventos_extremos} dias",
            delta=f"{(eventos_extremos/len(df_filtered)*100):.1f}% do período"
        )
    
    # Insights automáticos
    st.subheader("💡 Insights Automáticos")
    insights = generate_insights(df_filtered, impacts)
    
    for insight in insights:
        st.markdown(f"""
        <div class="insight-box">
            {insight}
        </div>
        """, unsafe_allow_html=True)
    
    # Gráfico de série temporal resumido
    st.subheader("📊 Evolução do Valor ao Longo do Tempo")
    
    # Preparar dados mensais
    df_monthly = df_filtered.copy()
    df_monthly['mes'] = df_monthly['data'].dt.to_period('M')
    df_monthly_agg = df_monthly.groupby('mes').agg({
        'valor': 'sum',
        'temp_media': 'mean',
        'precipitacao_total': 'sum'
    }).reset_index()
    df_monthly_agg['mes'] = df_monthly_agg['mes'].dt.to_timestamp()
    
    # Criar gráfico com eixo duplo
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Valor Mensal do Negócio', 'Condições Climáticas'),
        vertical_spacing=0.15,
        row_heights=[0.6, 0.4]
    )
    
    # Gráfico de valor
    fig.add_trace(
        go.Scatter(
            x=df_monthly_agg['mes'],
            y=df_monthly_agg['valor'],
            mode='lines+markers',
            name='Valor',
            line=dict(color='#1f77b4', width=2),
            marker=dict(size=6)
        ),
        row=1, col=1
    )
    
    # Gráfico de temperatura
    fig.add_trace(
        go.Scatter(
            x=df_monthly_agg['mes'],
            y=df_monthly_agg['temp_media'],
            mode='lines',
            name='Temperatura Média',
            line=dict(color='#ff7f0e', width=1.5)
        ),
        row=2, col=1
    )
    
    # Gráfico de precipitação
    fig.add_trace(
        go.Bar(
            x=df_monthly_agg['mes'],
            y=df_monthly_agg['precipitacao_total'],
            name='Precipitação Total',
            marker=dict(color='#17becf', opacity=0.5),
            yaxis='y2'
        ),
        row=2, col=1
    )
    
    fig.update_xaxes(title_text="", row=1, col=1)
    fig.update_xaxes(title_text="Período", row=2, col=1)
    fig.update_yaxes(title_text="Valor (R$)", row=1, col=1)
    fig.update_yaxes(title_text="Temperatura (°C)", row=2, col=1)
    
    fig.update_layout(height=600, showlegend=True, hovermode='x unified')
    st.plotly_chart(fig, use_container_width=True)

# TAB 2: ANÁLISE TEMPORAL
with tab2:
    st.header("📈 Análise Temporal Detalhada")
    
    # Seletor de variável climática
    climate_options = [
        ('temp_media', 'Temperatura Média'),
        ('precipitacao_total', 'Precipitação'),
        ('umid_mediana', 'Umidade'),
        ('rad_mediana', 'Radiação Solar'),
        ('vento_vel_media', 'Velocidade do Vento')
    ]
    
    climate_var = st.selectbox(
        "Selecione a variável climática para análise:",
        options=climate_options,
        format_func=lambda x: x[1]
    )
    
    # Preparar dados diários com média móvel
    df_daily = df_filtered.copy()
    df_daily['valor_ma7'] = df_daily['valor'].rolling(window=7, min_periods=1).mean()
    df_daily[f'{climate_var[0]}_ma7'] = df_daily[climate_var[0]].rolling(window=7, min_periods=1).mean()
    
    # Gráfico temporal duplo
    fig_temporal = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        subplot_titles=(f'Valor do Negócio', f'{climate_var[1]}'),
        vertical_spacing=0.1
    )
    
    # Adicionar valor
    fig_temporal.add_trace(
        go.Scatter(
            x=df_daily['data'],
            y=df_daily['valor'],
            mode='lines',
            name='Valor Diário',
            line=dict(color='lightblue', width=0.5),
            opacity=0.3
        ),
        row=1, col=1
    )
    
    fig_temporal.add_trace(
        go.Scatter(
            x=df_daily['data'],
            y=df_daily['valor_ma7'],
            mode='lines',
            name='Média Móvel 7 dias',
            line=dict(color='blue', width=2)
        ),
        row=1, col=1
    )
    
    # Adicionar variável climática
    fig_temporal.add_trace(
        go.Scatter(
            x=df_daily['data'],
            y=df_daily[climate_var[0]],
            mode='lines',
            name=f'{climate_var[1]} Diário',
            line=dict(color='lightcoral', width=0.5),
            opacity=0.3
        ),
        row=2, col=1
    )
    
    fig_temporal.add_trace(
        go.Scatter(
            x=df_daily['data'],
            y=df_daily[f'{climate_var[0]}_ma7'],
            mode='lines',
            name=f'{climate_var[1]} - Média Móvel 7 dias',
            line=dict(color='red', width=2)
        ),
        row=2, col=1
    )
    
    fig_temporal.update_layout(height=600, showlegend=True)
    fig_temporal.update_yaxes(title_text="Valor (R$)", row=1, col=1)
    fig_temporal.update_yaxes(title_text=climate_var[1], row=2, col=1)
    fig_temporal.update_xaxes(title_text="Data", row=2, col=1)
    
    st.plotly_chart(fig_temporal, use_container_width=True)

# TAB 3: CORRELAÇÕES
with tab3:
    st.header("🔍 Análise de Correlações")
    
    # Matriz de correlação
    climate_cols = ['valor', 'temp_media', 'precipitacao_total', 'umid_mediana', 'rad_mediana', 'vento_vel_media']
    available_cols = [col for col in climate_cols if col in df_filtered.columns]
    
    if len(available_cols) > 1:
        corr_matrix = df_filtered[available_cols].corr()
        
        # Heatmap de correlação
        fig_corr = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            title="Matriz de Correlação - Variáveis Climáticas vs Valor do Negócio",
            color_continuous_scale="RdBu_r"
        )
        
        fig_corr.update_layout(height=500)
        st.plotly_chart(fig_corr, use_container_width=True)
        
        # Análise detalhada de correlações
        st.subheader("📊 Correlações com Valor do Negócio")
        
        col1, col2 = st.columns(2)
        
        correlations_with_value = corr_matrix['valor'].drop('valor').abs().sort_values(ascending=False)
        
        with col1:
            st.markdown("**Variáveis mais correlacionadas:**")
            for var, corr in correlations_with_value.head(3).items():
                direction = "positiva" if corr_matrix.loc['valor', var] > 0 else "negativa"
                st.markdown(f"- **{var}**: {corr:.3f} ({direction})")
        
        with col2:
            # Gráfico de barras das correlações
            fig_bar = px.bar(
                x=correlations_with_value.values,
                y=correlations_with_value.index,
                orientation='h',
                title="Correlação Absoluta com Valor"
            )
            fig_bar.update_layout(height=300)
            st.plotly_chart(fig_bar, use_container_width=True)

# TAB 4: IMPACTOS DO CLIMA
with tab4:
    st.header("💰 Análise de Impactos Climáticos")
    
    # Resumo dos impactos
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            label="🌧️ Impacto Chuva Forte",
            value=f"{impacts['chuva_forte']:.1f}%",
            delta="vs dias normais"
        )
    
    with col2:
        st.metric(
            label="🌡️ Impacto Calor Extremo",
            value=f"{impacts['calor_extremo']:.1f}%",
            delta="vs dias normais"
        )
    
    with col3:
        st.metric(
            label="💨 Impacto Vento Forte",
            value=f"{impacts['vento_forte']:.1f}%",
            delta="vs dias normais"
        )
    
    # Análise por evento climático
    st.subheader("📊 Distribuição de Valores por Condição Climática")
    
    # Preparar dados para análise
    conditions = []
    
    for idx, row in df_filtered.iterrows():
        if row['chuva_forte']:
            conditions.append('Chuva Forte')
        elif row['calor_extremo']:
            conditions.append('Calor Extremo')
        elif row['vento_forte']:
            conditions.append('Vento Forte')
        else:
            conditions.append('Normal')
    
    df_analysis = df_filtered.copy()
    df_analysis['condicao'] = conditions
    
    # Box plot por condição
    fig_box = px.box(
        df_analysis,
        x='condicao',
        y='valor',
        title="Distribuição de Valores por Condição Climática"
    )
    st.plotly_chart(fig_box, use_container_width=True)

# TAB 5: EXPLORAÇÃO INTERATIVA
with tab5:
    st.header("🎯 Exploração Interativa")
    
    # Filtros interativos
    col1, col2 = st.columns(2)
    
    with col1:
        temp_range = st.slider(
            "Faixa de Temperatura (°C)",
            float(df_filtered['temp_media'].min()),
            float(df_filtered['temp_media'].max()),
            (float(df_filtered['temp_media'].min()), float(df_filtered['temp_media'].max()))
        )
    
    with col2:
        precip_max = st.slider(
            "Precipitação máxima (mm)",
            0.0,
            float(df_filtered['precipitacao_total'].max()),
            float(df_filtered['precipitacao_total'].max())
        )
    
    # Aplicar filtros
    df_interactive = df_filtered[
        (df_filtered['temp_media'] >= temp_range[0]) &
        (df_filtered['temp_media'] <= temp_range[1]) &
        (df_filtered['precipitacao_total'] <= precip_max)
    ]
    
    # Scatter plot interativo
    fig_scatter = px.scatter(
        df_interactive,
        x='temp_media',
        y='valor',
        size='precipitacao_total',
        color='umid_mediana',
        hover_data=['data', 'vento_vel_media'],
        title="Relação Temperatura vs Valor (tamanho = precipitação, cor = umidade)"
    )
    
    st.plotly_chart(fig_scatter, use_container_width=True)
    
    # Estatísticas dos dados filtrados
    st.subheader("📈 Estatísticas dos Dados Filtrados")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Registros", len(df_interactive))
    
    with col2:
        st.metric("Valor Médio", f"R$ {df_interactive['valor'].mean()/1e3:.1f}K")
    
    with col3:
        st.metric("Temperatura Média", f"{df_interactive['temp_media'].mean():.1f}°C")

# TAB 6: EXPORTAR RELATÓRIO
with tab6:
    st.header("📄 Exportar Relatório")
    
    # Preparar dados para exportação
    export_data = {
        'Resumo_Geral': {
            'Dataset': selected_dataset,
            'Período': f"{df_filtered['data'].min().strftime('%d/%m/%Y')} a {df_filtered['data'].max().strftime('%d/%m/%Y')}",
            'Valor_Total': f"R$ {df_filtered['valor'].sum()/1e6:.2f}M",
            'Valor_Médio_Diário': f"R$ {df_filtered['valor'].mean()/1e3:.1f}K",
            'Dias_Analisados': len(df_filtered)
        },
        'Impactos_Climáticos': impacts,
        'Insights': insights
    }
    
    # Botão de download CSV
    csv_data = df_filtered.to_csv(index=False)
    st.download_button(
        label="📥 Download Dados (CSV)",
        data=csv_data,
        file_name=f"climate_business_data_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
    
    # Resumo dos principais insights
    st.subheader("🎯 Principais Descobertas")
    
    for i, insight in enumerate(insights[:5], 1):
        st.markdown(f"{i}. {insight}")
    
    # Recomendações
    st.subheader("💡 Recomendações Estratégicas")
    
    recommendations = []
    
    if impacts['chuva_forte'] < -10:
        recommendations.append("📌 Implementar estratégias de mitigação para dias de chuva forte")
    
    if impacts['calor_extremo'] > 10:
        recommendations.append("📌 Aproveitar dias de calor extremo com promoções específicas")
    
    if abs(impacts['vento_forte']) > 5:
        recommendations.append("📌 Monitorar previsões de vento forte para ajustar operações")
    
    for rec in recommendations:
        st.markdown(rec)
    
    st.success("✅ Dashboard carregado com sucesso! Use os filtros e abas para explorar os dados.")

# Footer
st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: gray;'>Climate x Business Analytics © 2025 | Desenvolvido com Streamlit</p>",
    unsafe_allow_html=True
)
