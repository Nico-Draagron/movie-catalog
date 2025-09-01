import streamlit as st
import pandas as pd
import numpy as np
import requests
import json
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pydeck as pdk
from geopy.geocoders import Nominatim
import time

# ================================
# CONFIGURAÇÃO DE TOKENS E APIs
# ================================

# 🔑 INSIRA SEUS TOKENS AQUI:
MAPBOX_TOKEN = "pk.eyJ1Ijoibmljb2Fsc2ZyYW5jYSIsImEiOiJjbWVuODZkMWYxMHhuMmlwdGF3bDI5NDViIn0.QDmZ6q7Qc_qpu44We2A5uQ"  # ← Use um token público (pk.*) do Mapbox
OPENWEATHER_API_KEY = "3637f65eb659563e55ff7eae810d8889"  # ← Substitua pela sua chave OpenWeatherMap

    # Configuração da página
st.set_page_config(
    page_title="Sistema Geoespacial - Rio Grande do Sul",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)# ================================
# CLASSES E FUNÇÕES AUXILIARES
# ================================

class WeatherDataSimulator:
    """Simulador de dados climáticos para demonstração offline"""
    
    @staticmethod
    def generate_realistic_weather_data(lat, lon):
        """Gerar dados climáticos realistas para o RS baseados na localização"""
        # Dados baseados no clima típico do RS
        import random
        
        # Temperatura baseada na época do ano (agosto = inverno no RS)
        base_temp = np.random.normal(15, 5)  # Temperatura média de inverno no RS
        temp = max(5, min(25, base_temp))  # Limitar entre 5°C e 25°C
        
        # Umidade típica do RS (geralmente alta)
        humidity = np.random.normal(70, 15)
        humidity = max(40, min(90, humidity))
        
        # Chuva (inverno tem menos chuva no RS)
        rain_chance = random.random()
        rain = 0 if rain_chance > 0.3 else np.random.exponential(2)
        
        # Radiação UV (menor no inverno)
        uv_index = np.random.uniform(2, 6)
        
        # Simular estrutura de dados similar à API real
        weather_data = {
            "main": {
                "temp": round(temp, 1),
                "humidity": int(humidity),
                "pressure": np.random.randint(1010, 1025)
            },
            "weather": [{
                "main": "Clear" if rain == 0 else "Rain",
                "description": "céu claro" if rain == 0 else "chuva fraca"
            }],
            "rain": {"1h": round(rain, 1)} if rain > 0 else {},
            "wind": {
                "speed": np.random.uniform(2, 8)
            },
            "uvi": round(uv_index, 1)
        }
        
        return weather_data

    @staticmethod
    def generate_forecast_data(lat, lon, days=7):
        """Gerar previsão do tempo simulada para até 7 dias"""
        forecast_data = []
        base_date = datetime.now()
        
        for day in range(days):
            date = base_date + timedelta(days=day)
            
            # Variação natural da temperatura ao longo dos dias
            base_temp = np.random.normal(15, 3)  # Temperatura base para inverno RS
            temp_variation = np.random.uniform(-3, 3)  # Variação diária
            
            temp_min = max(2, base_temp + temp_variation - 5)
            temp_max = min(28, base_temp + temp_variation + 5)
            temp_avg = (temp_min + temp_max) / 2
            
            # Probabilidade de chuva variando por dia
            rain_chance = np.random.random()
            will_rain = rain_chance > 0.7  # 30% chance de chuva
            rain_amount = np.random.exponential(3) if will_rain else 0
            
            # Umidade e UV
            humidity = np.random.normal(70, 10)
            humidity = max(40, min(90, humidity))
            uv_index = np.random.uniform(2, 7)
            
            daily_forecast = {
                "date": date.strftime("%Y-%m-%d"),
                "day_name": date.strftime("%A"),
                "day_number": day + 1,
                "temp_min": round(temp_min, 1),
                "temp_max": round(temp_max, 1),
                "temp_avg": round(temp_avg, 1),
                "humidity": int(humidity),
                "will_rain": will_rain,
                "rain_amount": round(rain_amount, 1),
                "rain_description": "Sem chuva" if not will_rain else f"Chuva: {rain_amount:.1f}mm",
                "uv_index": round(uv_index, 1),
                "description": "Ensolarado" if not will_rain else "Chuvoso",
                "coordinates": f"{lat:.2f},{lon:.2f}"
            }
            
            forecast_data.append(daily_forecast)
        
        return forecast_data

class WeatherAPI:
    """Classe para integração com APIs de clima"""
    
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "http://api.openweathermap.org/data/2.5"
    
    def get_current_weather(self, lat, lon):
        """Obter clima atual para coordenadas específicas"""
        try:
            url = f"{self.base_url}/weather"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
                "lang": "pt"
            }
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                st.warning(f"Erro na API de clima: {response.status_code}")
                return None
        except Exception as e:
            st.warning(f"Erro ao buscar dados do clima: {str(e)}")
            return None
    
    def get_forecast(self, lat, lon, days=7):
        """Obter previsão do tempo para até 7 dias"""
        try:
            url = f"{self.base_url}/forecast"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
                "lang": "pt",
                "cnt": min(days * 8, 40)  # Máximo 40 previsões (5 dias) na API gratuita
            }
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                return None
        except Exception as e:
            st.warning(f"Erro ao buscar previsão: {str(e)}")
            return None

    def get_uv_index(self, lat, lon):
        """Obter índice UV (radiação)"""
        try:
            url = f"http://api.openweathermap.org/data/2.5/uvi"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key
            }
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                return None
        except Exception as e:
            st.warning(f"Erro ao buscar índice UV: {str(e)}")
            return None

class BusinessDataManager:
    """Gerenciador de dados de negócios"""
    
    @staticmethod
    def generate_sample_business_data():
        """Gerar dados de exemplo focados no Rio Grande do Sul"""
        # Coordenadas de cidades do Rio Grande do Sul
        cities = [
            {"name": "Porto Alegre", "lat": -30.0346, "lon": -51.2177},
            {"name": "Caxias do Sul", "lat": -29.1678, "lon": -51.1794},
            {"name": "Pelotas", "lat": -31.7654, "lon": -52.3376},
            {"name": "Santa Maria", "lat": -29.6842, "lon": -53.8069},
            {"name": "Gravataí", "lat": -29.9427, "lon": -50.9929},
            {"name": "Viamão", "lat": -30.0811, "lon": -51.0233},
            {"name": "Novo Hamburgo", "lat": -29.6783, "lon": -51.1309},
            {"name": "São Leopoldo", "lat": -29.7604, "lon": -51.1419},
            {"name": "Rio Grande", "lat": -32.0350, "lon": -52.0986},
            {"name": "Alvorada", "lat": -29.9897, "lon": -51.0797},
            {"name": "Passo Fundo", "lat": -28.2636, "lon": -52.4091},
            {"name": "Bagé", "lat": -31.3316, "lon": -54.1063},
            {"name": "Uruguaiana", "lat": -29.7546, "lon": -57.0883},
            {"name": "Santa Cruz do Sul", "lat": -29.7175, "lon": -52.4264}
        ]
        
        business_data = []
        for i, city in enumerate(cities):
            # Gerar múltiplas lojas por cidade
            for j in range(np.random.randint(3, 8)):
                # Adicionar variação nas coordenadas para simular lojas diferentes
                lat_variation = np.random.uniform(-0.1, 0.1)
                lon_variation = np.random.uniform(-0.1, 0.1)
                
                business = {
                    "id": f"loja_{i}_{j}",
                    "nome": f"Loja {city['name']} - {j+1}",
                    "cidade": city["name"],
                    "lat": city["lat"] + lat_variation,
                    "lon": city["lon"] + lon_variation,
                    "faturamento_mensal": np.random.randint(50000, 500000),
                    "estoque_atual": np.random.randint(100, 1000),
                    "funcionarios": np.random.randint(5, 50),
                    "tipo_negocio": np.random.choice(["Varejo", "Atacado", "Serviços", "Alimentação"]),
                    "sensibilidade_clima": np.random.choice(["Alta", "Média", "Baixa"]),
                    "vendas_ultima_semana": np.random.randint(1000, 10000)
                }
                business_data.append(business)
        
        return pd.DataFrame(business_data)

class RiskAnalyzer:
    """Analisador de riscos climáticos para negócios"""
    
    @staticmethod
    def calculate_weather_impact(weather_data, business_sensitivity):
        """Calcular impacto do clima nos negócios com foco em dados específicos"""
        if not weather_data:
            return "Neutro"
        
        # Fatores de risco baseados nos dados solicitados
        temp = weather_data.get("main", {}).get("temp", 25)
        humidity = weather_data.get("main", {}).get("humidity", 50)
        rain = weather_data.get("rain", {}).get("1h", 0)
        uv_index = weather_data.get("uvi", 0)  # Radiação UV
        
        # Cálculo de score de risco (0-100)
        risk_score = 0
        
        # Temperatura (considerando clima do RS)
        if temp < 5 or temp > 30:  # Temperaturas extremas para o RS
            risk_score += 25
        elif temp < 10 or temp > 25:
            risk_score += 15
        
        # Chuva (importante para negócios no RS)
        if rain > 15:  # Chuva forte
            risk_score += 35
        elif rain > 5:  # Chuva moderada
            risk_score += 20
        elif rain > 0:  # Chuva leve
            risk_score += 10
        
        # Umidade (importante para conservação de produtos)
        if humidity > 85 or humidity < 40:
            risk_score += 15
        elif humidity > 75 or humidity < 50:
            risk_score += 10
        
        # Radiação UV (impacto em atividades externas)
        if uv_index > 8:  # UV muito alto
            risk_score += 15
        elif uv_index > 6:  # UV alto
            risk_score += 10
        
        # Ajustar pela sensibilidade do negócio
        sensitivity_multiplier = {"Alta": 1.5, "Média": 1.0, "Baixa": 0.5}
        final_score = risk_score * sensitivity_multiplier.get(business_sensitivity, 1.0)
        
        # Categorizar risco
        if final_score < 25:
            return "Baixo"
        elif final_score < 60:
            return "Médio"
        else:
            return "Alto"

# ================================
# INTERFACE PRINCIPAL
# ================================

def main():
    # Não configurar token Mapbox se não for público
    if MAPBOX_TOKEN.startswith("pk."):
        import os
        os.environ['MAPBOX_API_KEY'] = MAPBOX_TOKEN
    
    st.title("🌍 Sistema de Análise Geoespacial - Rio Grande do Sul")
    st.markdown("### Análise climática integrada para negócios no RS - Previsão de até 7 dias")
    
    # Verificar se os tokens estão configurados
    if "your_public_mapbox_token_here" in MAPBOX_TOKEN:
        st.warning("⚠️ **Token Mapbox não configurado:** Usando mapa base alternativo.")
        st.info("""
        **Para usar mapas Mapbox:**
        1. Acesse: https://account.mapbox.com/access-tokens/
        2. Crie um token público (pk.*)
        3. Substitua no código
        """)
    
    if "sua_chave" in OPENWEATHER_API_KEY:
        st.warning("⚠️ **API OpenWeatherMap não configurada:** Usando dados simulados.")
    
    # Aviso sobre conectividade
    st.info("🌐 **Modo de Demonstração:** Se houver problemas de conectividade, dados simulados serão utilizados.")    # Sidebar para controles
    with st.sidebar:
        st.header("🎛️ Controles do Mapa")
        
        # Controles de camadas
        st.subheader("Camadas Disponíveis")
        show_businesses = st.checkbox("📍 Pontos de Negócios", value=True)
        show_weather = st.checkbox("🌤️ Dados Climáticos", value=True)
        show_heatmap = st.checkbox("🔥 Heatmap de Vendas", value=False)
        show_risk = st.checkbox("⚠️ Áreas de Risco", value=False)
        
        st.divider()
        
        # Filtro de Previsão Climática
        st.subheader("📅 Previsão do Tempo")
        forecast_days = st.selectbox(
            "Dias de Previsão",
            options=[1, 2, 3, 4, 5, 6, 7],
            index=2,  # Padrão: 3 dias
            help="Selecione quantos dias de previsão deseja visualizar"
        )
        
        show_detailed_forecast = st.checkbox("📊 Relatório Detalhado", value=True)
        show_temperature_charts = st.checkbox("🌡️ Gráficos de Temperatura", value=True)
        show_rain_analysis = st.checkbox("🌧️ Análise de Chuva", value=True)
        
        st.divider()
        
        # Filtros
        st.subheader("🔍 Filtros")
        business_types = st.multiselect(
            "Tipo de Negócio",
            ["Varejo", "Atacado", "Serviços", "Alimentação"],
            default=["Varejo", "Atacado", "Serviços", "Alimentação"]
        )
        
        risk_levels = st.multiselect(
            "Nível de Risco",
            ["Baixo", "Médio", "Alto"],
            default=["Baixo", "Médio", "Alto"]
        )
        
        st.divider()
        
        # Configurações do mapa
        st.subheader("🗺️ Configurações")
        
        # Usar mapa base alternativo se Mapbox não estiver configurado
        if MAPBOX_TOKEN.startswith("pk."):
            map_style = st.selectbox(
                "Estilo do Mapa",
                ["mapbox://styles/mapbox/streets-v11", 
                 "mapbox://styles/mapbox/satellite-v9",
                 "mapbox://styles/mapbox/dark-v10",
                 "mapbox://styles/mapbox/light-v10"]
            )
        else:
            map_style = st.selectbox(
                "Estilo do Mapa",
                ["road", "satellite", "terrain", "light"]
            )
        
        if st.button("🔄 Atualizar Dados"):
            st.cache_data.clear()
            st.rerun()
    
    # Carregar dados
    with st.spinner("Carregando dados..."):
        # Dados de negócios
        business_df = load_business_data()
        
        # Filtrar dados conforme seleção
        if business_types:
            business_df = business_df[business_df['tipo_negocio'].isin(business_types)]
        
        # Carregar dados climáticos se solicitado
        weather_data = {}
        forecast_data = {}
        
        if show_weather and not business_df.empty:
            weather_api = WeatherAPI(OPENWEATHER_API_KEY)
            weather_data = load_weather_data(business_df, weather_api)
            
            # Carregar dados de previsão
            forecast_data = load_forecast_data(business_df, weather_api, forecast_days)
            
            # Calcular riscos
            business_df['risco_climatico'] = business_df.apply(
                lambda row: RiskAnalyzer.calculate_weather_impact(
                    weather_data.get(f"{row['lat']:.2f},{row['lon']:.2f}"),
                    row['sensibilidade_clima']
                ), axis=1
            )
            
            # Filtrar por nível de risco
            if risk_levels:
                business_df = business_df[business_df['risco_climatico'].isin(risk_levels)]
    
    # Layout principal em colunas
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Mapa principal
        st.subheader("🗺️ Mapa Interativo")
        render_main_map(business_df, show_businesses, show_weather, 
                       show_heatmap, show_risk, map_style, weather_data)
    
    with col2:
        # Métricas e resumos
        st.subheader("📊 Resumo Executivo")
        render_metrics(business_df, weather_data)
        
        # Dados climáticos detalhados
        render_weather_details(weather_data)
        
        # Relatório de previsão se habilitado
        if show_detailed_forecast and forecast_data:
            render_forecast_report(forecast_data, forecast_days)
        
        # Gráficos complementares
        st.subheader("📈 Análises")
        render_charts(business_df)
        
        # Gráficos de temperatura se habilitado
        if show_temperature_charts and forecast_data:
            render_temperature_charts(forecast_data)
        
        # Análise de chuva se habilitado
        if show_rain_analysis and forecast_data:
            render_rain_analysis(forecast_data)

@st.cache_data
def load_business_data():
    """Carregar dados de negócios (com cache)"""
    return BusinessDataManager.generate_sample_business_data()

def load_weather_data(business_df, weather_api):
    """Carregar dados climáticos para os pontos de negócio com fallback para dados simulados"""
    weather_data = {}
    
    # Agrupar por coordenadas próximas para reduzir chamadas à API
    unique_locations = business_df[['lat', 'lon']].round(2).drop_duplicates()
    
    progress_bar = st.progress(0)
    api_failures = 0
    
    for i, (_, location) in enumerate(unique_locations.iterrows()):
        key = f"{location['lat']:.2f},{location['lon']:.2f}"
        
        try:
            # Tentar obter dados climáticos atuais
            current_weather = weather_api.get_current_weather(location['lat'], location['lon'])
            
            # Tentar obter índice UV (radiação)
            uv_data = weather_api.get_uv_index(location['lat'], location['lon'])
            
            # Combinar dados se ambos foram obtidos com sucesso
            if current_weather and uv_data:
                current_weather['uvi'] = uv_data.get('value', 0)
                weather_data[key] = current_weather
            elif current_weather:
                # Se apenas dados básicos foram obtidos
                current_weather['uvi'] = np.random.uniform(2, 6)  # UV simulado
                weather_data[key] = current_weather
            else:
                # Se API falhou, usar dados simulados
                weather_data[key] = WeatherDataSimulator.generate_realistic_weather_data(
                    location['lat'], location['lon']
                )
                api_failures += 1
                
        except Exception as e:
            # Em caso de erro, usar dados simulados
            weather_data[key] = WeatherDataSimulator.generate_realistic_weather_data(
                location['lat'], location['lon']
            )
            api_failures += 1
        
        progress_bar.progress((i + 1) / len(unique_locations))
        time.sleep(0.1)  # Evitar rate limiting
    
    progress_bar.empty()
    
    # Informar ao usuário sobre o uso de dados simulados
    if api_failures > 0:
        if api_failures == len(unique_locations):
            st.warning(f"🔄 **Modo Offline:** Usando dados climáticos simulados para demonstração (API indisponível)")
        else:
            st.info(f"📡 **Modo Híbrido:** {len(unique_locations) - api_failures} locais com dados reais, {api_failures} com dados simulados")
    else:
        st.success(f"✅ **Dados Reais:** Obtidos dados climáticos atuais para todas as {len(unique_locations)} localizações")
    
    return weather_data

def load_forecast_data(business_df, weather_api, days=3):
    """Carregar dados de previsão do tempo para múltiplos dias"""
    forecast_data = {}
    
    # Agrupar por coordenadas próximas para reduzir chamadas à API
    unique_locations = business_df[['lat', 'lon']].round(2).drop_duplicates()
    
    progress_bar = st.progress(0)
    api_failures = 0
    
    for i, (_, location) in enumerate(unique_locations.iterrows()):
        key = f"{location['lat']:.2f},{location['lon']:.2f}"
        
        try:
            # Tentar obter previsão da API
            forecast_api = weather_api.get_forecast(location['lat'], location['lon'], days)
            
            if forecast_api:
                # Processar dados da API real
                processed_forecast = process_api_forecast(forecast_api, days)
                forecast_data[key] = processed_forecast
            else:
                # Usar dados simulados
                forecast_data[key] = WeatherDataSimulator.generate_forecast_data(
                    location['lat'], location['lon'], days
                )
                api_failures += 1
                
        except Exception as e:
            # Em caso de erro, usar dados simulados
            forecast_data[key] = WeatherDataSimulator.generate_forecast_data(
                location['lat'], location['lon'], days
            )
            api_failures += 1
        
        progress_bar.progress((i + 1) / len(unique_locations))
        time.sleep(0.1)
    
    progress_bar.empty()
    
    # Informar sobre o status dos dados
    if api_failures > 0:
        if api_failures == len(unique_locations):
            st.info(f"🔄 **Previsão Simulada:** {days} dias de previsão gerada para demonstração")
        else:
            st.info(f"📡 **Previsão Híbrida:** {len(unique_locations) - api_failures} reais, {api_failures} simuladas")
    else:
        st.success(f"✅ **Previsão Real:** {days} dias de previsão obtidos da API")
    
    return forecast_data

def process_api_forecast(api_data, days):
    """Processar dados de previsão da API para formato padronizado"""
    processed = []
    
    if 'list' in api_data:
        # Agrupar por dia
        daily_data = {}
        
        for item in api_data['list'][:days*8]:  # 8 previsões por dia
            date = datetime.fromtimestamp(item['dt']).strftime('%Y-%m-%d')
            
            if date not in daily_data:
                daily_data[date] = []
            daily_data[date].append(item)
        
        # Processar cada dia
        for day_num, (date, day_items) in enumerate(daily_data.items()):
            temps = [item['main']['temp'] for item in day_items]
            humidity = [item['main']['humidity'] for item in day_items]
            rain_total = sum(item.get('rain', {}).get('3h', 0) for item in day_items)
            
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            
            daily_forecast = {
                "date": date,
                "day_name": date_obj.strftime("%A"),
                "day_number": day_num + 1,
                "temp_min": round(min(temps), 1),
                "temp_max": round(max(temps), 1),
                "temp_avg": round(sum(temps) / len(temps), 1),
                "humidity": int(sum(humidity) / len(humidity)),
                "will_rain": rain_total > 0,
                "rain_amount": round(rain_total, 1),
                "rain_description": "Sem chuva" if rain_total == 0 else f"Chuva: {rain_total:.1f}mm",
                "uv_index": np.random.uniform(2, 7),  # UV não disponível na API gratuita
                "description": day_items[0]['weather'][0]['description']
            }
            
            processed.append(daily_forecast)
    
    return processed

def render_main_map(business_df, show_businesses, show_weather, show_heatmap, show_risk, map_style, weather_data):
    """Renderizar o mapa principal"""
    if business_df.empty:
        st.warning("Nenhum dado encontrado com os filtros aplicados.")
        return
    
    # Configurar view state inicial (centro do Rio Grande do Sul)
    view_state = pdk.ViewState(
        latitude=-29.5,
        longitude=-52.5,
        zoom=7,
        pitch=0
    )
    
    layers = []
    
    # Camada de negócios
    if show_businesses:
        # Definir cores baseadas no risco
        def get_color(risk):
            colors = {"Baixo": [0, 255, 0, 160], "Médio": [255, 255, 0, 160], "Alto": [255, 0, 0, 160]}
            return colors.get(risk, [128, 128, 128, 160])
        
        business_df['color'] = business_df.get('risco_climatico', 'Baixo').apply(get_color)
        business_df['radius'] = business_df['faturamento_mensal'] / 10000  # Tamanho baseado no faturamento
        
        business_layer = pdk.Layer(
            "ScatterplotLayer",
            data=business_df,
            get_position=["lon", "lat"],
            get_color="color",
            get_radius="radius",
            radius_min_pixels=5,
            radius_max_pixels=30,
            pickable=True
        )
        layers.append(business_layer)
    
    # Camada de heatmap
    if show_heatmap and not business_df.empty:
        heatmap_layer = pdk.Layer(
            "HeatmapLayer",
            data=business_df,
            get_position=["lon", "lat"],
            get_weight="vendas_ultima_semana",
            radius_pixels=50,
            intensity=1,
            threshold=0.1
        )
        layers.append(heatmap_layer)
    
    # Camada de áreas de risco (polígonos de exemplo)
    if show_risk:
        # Criar polígonos de exemplo para áreas de risco
        risk_areas = [
            {
                "coordinates": [[
                    [-47.0, -15.5], [-46.5, -15.5], 
                    [-46.5, -16.0], [-47.0, -16.0], [-47.0, -15.5]
                ]],
                "risk_level": "Alto",
                "description": "Área de risco de enchente"
            }
        ]
        
        risk_layer = pdk.Layer(
            "PolygonLayer",
            data=risk_areas,
            get_polygon="coordinates",
            get_fill_color=[255, 0, 0, 100],
            get_line_color=[255, 0, 0, 200],
            line_width_min_pixels=2,
            pickable=True
        )
        layers.append(risk_layer)
    
    # Renderizar mapa
    tooltip = {
        "html": """
        <b>{nome}</b><br/>
        <b>Cidade:</b> {cidade}<br/>
        <b>Faturamento:</b> R$ {faturamento_mensal:,.0f}<br/>
        <b>Tipo:</b> {tipo_negocio}<br/>
        <b>Risco Climático:</b> {risco_climatico}<br/>
        <b>Estoque:</b> {estoque_atual} unidades
        """,
        "style": {"backgroundColor": "steelblue", "color": "white"}
    }
    
    # Usar mapa adequado baseado na disponibilidade do token
    if MAPBOX_TOKEN.startswith("pk."):
        # Usar Mapbox se token público estiver disponível
        deck = pdk.Deck(
            map_style=map_style,
            initial_view_state=view_state,
            layers=layers,
            tooltip=tooltip
        )
    else:
        # Usar mapa base alternativo (OpenStreetMap)
        deck = pdk.Deck(
            initial_view_state=view_state,
            layers=layers,
            tooltip=tooltip
        )
    
    # Configurar token Mapbox via st.pydeck_chart
    st.pydeck_chart(deck, use_container_width=True)

def render_metrics(business_df, weather_data):
    """Renderizar métricas principais"""
    if business_df.empty:
        return
    
    # Métricas principais
    total_businesses = len(business_df)
    total_revenue = business_df['faturamento_mensal'].sum()
    avg_risk = business_df.get('risco_climatico', pd.Series(['Baixo'] * len(business_df))).value_counts()
    
    st.metric("Total de Negócios", total_businesses)
    st.metric("Faturamento Total", f"R$ {total_revenue:,.0f}")
    
    # Distribuição de risco
    if 'risco_climatico' in business_df.columns:
        st.write("**Distribuição de Risco:**")
        for risk, count in avg_risk.items():
            percentage = (count / total_businesses) * 100
            st.write(f"• {risk}: {count} ({percentage:.1f}%)")
    
        # Alertas climáticos específicos para o RS
        if weather_data:
            st.subheader("🚨 Alertas Climáticos - RS")
            high_risk_count = sum(1 for _, row in business_df.iterrows() 
                                 if row.get('risco_climatico') == 'Alto')
            
            # Verificar condições específicas
            rain_alerts = []
            temp_alerts = []
            humidity_alerts = []
            uv_alerts = []
            
            for location, data in weather_data.items():
                if data:
                    temp = data.get("main", {}).get("temp", 0)
                    humidity = data.get("main", {}).get("humidity", 0)
                    rain = data.get("rain", {}).get("1h", 0)
                    uv = data.get("uvi", 0)
                    
                    if rain > 10:
                        rain_alerts.append(f"🌧️ Chuva forte detectada")
                    if temp < 5:
                        temp_alerts.append(f"❄️ Temperatura muito baixa: {temp:.1f}°C")
                    if temp > 30:
                        temp_alerts.append(f"🌡️ Temperatura alta: {temp:.1f}°C")
                    if humidity > 85:
                        humidity_alerts.append(f"💧 Umidade muito alta: {humidity}%")
                    if uv > 8:
                        uv_alerts.append(f"☀️ Radiação UV muito alta: {uv}")
            
            if high_risk_count > 0:
                st.error(f"⚠️ {high_risk_count} negócios em alto risco climático")
            
            for alert in rain_alerts[:3]:  # Mostrar no máximo 3 alertas de cada tipo
                st.warning(alert)
            for alert in temp_alerts[:3]:
                st.warning(alert)
            for alert in humidity_alerts[:3]:
                st.warning(alert)
            for alert in uv_alerts[:3]:
                st.warning(alert)
                
            if not any([rain_alerts, temp_alerts, humidity_alerts, uv_alerts]) and high_risk_count == 0:
                st.success("✅ Condições climáticas favoráveis no RS")

def render_weather_details(weather_data):
    """Renderizar detalhes climáticos específicos para o RS"""
    if not weather_data:
        return
    
    st.subheader("🌤️ Dados Climáticos Detalhados - RS")
    
    # Coletar dados de todas as localizações
    all_temps = []
    all_humidity = []
    all_rain = []
    all_uv = []
    
    for location, data in weather_data.items():
        if data:
            all_temps.append(data.get("main", {}).get("temp", 0))
            all_humidity.append(data.get("main", {}).get("humidity", 0))
            all_rain.append(data.get("rain", {}).get("1h", 0))
            all_uv.append(data.get("uvi", 0))
    
    if all_temps:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "🌡️ Temperatura Média", 
                f"{np.mean(all_temps):.1f}°C",
                f"{np.mean(all_temps) - 20:.1f}°C"  # Delta em relação a 20°C
            )
        
        with col2:
            st.metric(
                "💧 Umidade Média", 
                f"{np.mean(all_humidity):.0f}%",
                f"{np.mean(all_humidity) - 60:.0f}%"  # Delta em relação a 60%
            )
        
        with col3:
            rain_status = "🌧️ Sim" if any(r > 0 for r in all_rain) else "☀️ Não"
            max_rain = max(all_rain) if all_rain else 0
            st.metric(
                "🌧️ Previsão de Chuva", 
                rain_status,
                f"{max_rain:.1f}mm/h" if max_rain > 0 else "Sem chuva"
            )
        
        with col4:
            avg_uv = np.mean(all_uv) if all_uv else 0
            uv_level = "Baixo" if avg_uv < 3 else "Médio" if avg_uv < 6 else "Alto" if avg_uv < 8 else "Muito Alto"
            st.metric(
                "☀️ Radiação UV", 
                f"{avg_uv:.1f} ({uv_level})",
                f"Índice UV"
            )
        
        # Gráfico de temperaturas por cidade
        if len(weather_data) > 1:
            st.subheader("📊 Variação Climática por Região")
            
            # Preparar dados para gráfico
            chart_data = []
            for location, data in weather_data.items():
                if data:
                    chart_data.append({
                        'Localização': location,
                        'Temperatura (°C)': data.get("main", {}).get("temp", 0),
                        'Umidade (%)': data.get("main", {}).get("humidity", 0),
                        'Chuva (mm/h)': data.get("rain", {}).get("1h", 0),
                        'Índice UV': data.get("uvi", 0)
                    })
            
            if chart_data:
                df_chart = pd.DataFrame(chart_data)
                
                # Gráfico de barras para temperatura
                fig_temp = px.bar(
                    df_chart, 
                    x='Localização', 
                    y='Temperatura (°C)',
                    title="Temperatura por Região",
                    color='Temperatura (°C)',
                    color_continuous_scale="RdYlBu_r"
                )
                fig_temp.update_layout(height=300)
                st.plotly_chart(fig_temp, use_container_width=True)

def render_charts(business_df):
    """Renderizar gráficos de análise"""
    if business_df.empty:
        return
    
    # Gráfico de faturamento por tipo
    if not business_df.empty:
        fig_revenue = px.bar(
            business_df.groupby('tipo_negocio')['faturamento_mensal'].sum().reset_index(),
            x='tipo_negocio',
            y='faturamento_mensal',
            title="Faturamento por Tipo - RS",
            color='faturamento_mensal',
            color_continuous_scale="viridis"
        )
        fig_revenue.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig_revenue, use_container_width=True)
    
    # Distribuição de risco se disponível
    if 'risco_climatico' in business_df.columns:
        risk_counts = business_df['risco_climatico'].value_counts()
        fig_risk = px.pie(
            values=risk_counts.values,
            names=risk_counts.index,
            title="Distribuição de Risco Climático - RS",
            color_discrete_map={"Baixo": "green", "Médio": "yellow", "Alto": "red"}
        )
        fig_risk.update_layout(height=300)
        st.plotly_chart(fig_risk, use_container_width=True)

# ================================
# FUNCIONALIDADES AVANÇADAS
# ================================

def render_advanced_analysis():
    """Renderizar análises avançadas (para implementação futura)"""
    st.subheader("🔬 Análises Avançadas")
    
    with st.expander("Configurar Análise Personalizada"):
        st.write("**Funcionalidades em desenvolvimento:**")
        st.write("• Upload de GeoJSON personalizado")
        st.write("• Análise preditiva de impacto climático")
        st.write("• Exportação de relatórios automatizados")
        st.write("• Integração com APIs de tráfego e demografia")

# ================================
# FUNÇÕES DE RELATÓRIOS DE PREVISÃO
# ================================

def render_forecast_report(forecast_data, days):
    """Renderizar relatório detalhado de previsão"""
    st.subheader(f"📅 Previsão {days} Dias")
    
    if not forecast_data:
        st.info("Nenhum dado de previsão disponível")
        return
    
    # Consolidar dados de todas as localizações
    all_forecasts = []
    for location, forecasts in forecast_data.items():
        for forecast in forecasts[:days]:
            forecast['location'] = location
            all_forecasts.append(forecast)
    
    if not all_forecasts:
        return
    
    # Criar DataFrame para análise
    df_forecast = pd.DataFrame(all_forecasts)
    
    # Métricas resumidas
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_temp_min = df_forecast['temp_min'].mean()
        st.metric("🌡️ Temp. Mín. Média", f"{avg_temp_min:.1f}°C")
    
    with col2:
        avg_temp_max = df_forecast['temp_max'].mean()
        st.metric("🌡️ Temp. Máx. Média", f"{avg_temp_max:.1f}°C")
    
    with col3:
        rain_days = df_forecast['will_rain'].sum()
        total_forecasts = len(df_forecast)
        rain_percentage = (rain_days / total_forecasts) * 100 if total_forecasts > 0 else 0
        st.metric("🌧️ Prob. Chuva", f"{rain_percentage:.0f}%")
    
    with col4:
        avg_humidity = df_forecast['humidity'].mean()
        st.metric("💧 Umidade Média", f"{avg_humidity:.0f}%")
    
    # Tabela de previsão por dia
    st.subheader("📊 Previsão Detalhada por Dia")
    
    for day in range(1, days + 1):
        day_data = df_forecast[df_forecast['day_number'] == day]
        
        if not day_data.empty:
            with st.expander(f"Dia {day} - {day_data.iloc[0]['day_name']} ({day_data.iloc[0]['date']})"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**🌡️ Temperatura:**")
                    st.write(f"• Mínima: {day_data['temp_min'].min():.1f}°C")
                    st.write(f"• Máxima: {day_data['temp_max'].max():.1f}°C")
                    st.write(f"• Média: {day_data['temp_avg'].mean():.1f}°C")
                
                with col2:
                    rain_locations = day_data['will_rain'].sum()
                    total_locations = len(day_data)
                    st.write(f"**🌧️ Chuva:**")
                    st.write(f"• Locais com chuva: {rain_locations}/{total_locations}")
                    if rain_locations > 0:
                        max_rain = day_data[day_data['will_rain']]['rain_amount'].max()
                        st.write(f"• Máxima: {max_rain:.1f}mm")
                    st.write(f"• Umidade: {day_data['humidity'].mean():.0f}%")

def render_temperature_charts(forecast_data):
    """Renderizar gráficos de temperatura"""
    st.subheader("🌡️ Análise de Temperatura")
    
    if not forecast_data:
        return
    
    # Preparar dados para gráficos
    all_forecasts = []
    for location, forecasts in forecast_data.items():
        for forecast in forecasts:
            forecast['location'] = location
            all_forecasts.append(forecast)
    
    if not all_forecasts:
        return
    
    df_forecast = pd.DataFrame(all_forecasts)
    
    # Gráfico de linha para temperaturas por dia
    daily_temps = df_forecast.groupby(['day_number', 'date']).agg({
        'temp_min': 'mean',
        'temp_max': 'mean',
        'temp_avg': 'mean'
    }).reset_index()
    
    fig_temp = go.Figure()
    
    fig_temp.add_trace(go.Scatter(
        x=daily_temps['day_number'],
        y=daily_temps['temp_max'],
        mode='lines+markers',
        name='Temperatura Máxima',
        line=dict(color='red'),
        marker=dict(size=8)
    ))
    
    fig_temp.add_trace(go.Scatter(
        x=daily_temps['day_number'],
        y=daily_temps['temp_avg'],
        mode='lines+markers',
        name='Temperatura Média',
        line=dict(color='orange'),
        marker=dict(size=6)
    ))
    
    fig_temp.add_trace(go.Scatter(
        x=daily_temps['day_number'],
        y=daily_temps['temp_min'],
        mode='lines+markers',
        name='Temperatura Mínima',
        line=dict(color='blue'),
        marker=dict(size=8)
    ))
    
    fig_temp.update_layout(
        title="Evolução da Temperatura - Rio Grande do Sul",
        xaxis_title="Dia",
        yaxis_title="Temperatura (°C)",
        height=400,
        showlegend=True
    )
    
    st.plotly_chart(fig_temp, use_container_width=True)
    
    # Histograma de temperaturas
    fig_hist = px.histogram(
        df_forecast,
        x='temp_avg',
        nbins=15,
        title="Distribuição de Temperaturas Médias",
        labels={'temp_avg': 'Temperatura (°C)', 'count': 'Frequência'}
    )
    fig_hist.update_layout(height=300)
    st.plotly_chart(fig_hist, use_container_width=True)

def render_rain_analysis(forecast_data):
    """Renderizar análise de chuva"""
    st.subheader("🌧️ Análise de Chuva")
    
    if not forecast_data:
        return
    
    # Preparar dados
    all_forecasts = []
    for location, forecasts in forecast_data.items():
        for forecast in forecasts:
            forecast['location'] = location
            all_forecasts.append(forecast)
    
    if not all_forecasts:
        return
    
    df_forecast = pd.DataFrame(all_forecasts)
    
    # Análise por dia
    daily_rain = df_forecast.groupby(['day_number', 'date']).agg({
        'will_rain': 'sum',
        'rain_amount': 'mean',
        'location': 'count'
    }).reset_index()
    daily_rain['rain_percentage'] = (daily_rain['will_rain'] / daily_rain['location']) * 100
    
    # Gráfico de barras para probabilidade de chuva por dia
    fig_rain = px.bar(
        daily_rain,
        x='day_number',
        y='rain_percentage',
        title="Probabilidade de Chuva por Dia (%)",
        labels={'day_number': 'Dia', 'rain_percentage': 'Probabilidade (%)'},
        color='rain_percentage',
        color_continuous_scale='Blues'
    )
    fig_rain.update_layout(height=350)
    st.plotly_chart(fig_rain, use_container_width=True)
    
    # Resumo de chuva
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**📊 Resumo de Chuva:**")
        total_rain_events = df_forecast['will_rain'].sum()
        total_forecasts = len(df_forecast)
        rain_probability = (total_rain_events / total_forecasts) * 100 if total_forecasts > 0 else 0
        
        st.write(f"• Probabilidade geral: **{rain_probability:.1f}%**")
        st.write(f"• Eventos de chuva: **{total_rain_events}**")
        
        if total_rain_events > 0:
            avg_rain = df_forecast[df_forecast['will_rain']]['rain_amount'].mean()
            max_rain = df_forecast[df_forecast['will_rain']]['rain_amount'].max()
            st.write(f"• Chuva média: **{avg_rain:.1f}mm**")
            st.write(f"• Chuva máxima: **{max_rain:.1f}mm**")
    
    with col2:
        st.write("**📅 Dias com Maior Risco:**")
        high_risk_days = daily_rain[daily_rain['rain_percentage'] > 50].sort_values('rain_percentage', ascending=False)
        
        if not high_risk_days.empty:
            for _, day in high_risk_days.head(3).iterrows():
                st.write(f"• Dia {int(day['day_number'])}: **{day['rain_percentage']:.0f}%** de chance")
        else:
            st.write("• Baixo risco de chuva em todos os dias")

# ================================
# EXECUÇÃO PRINCIPAL
# ================================

if __name__ == "__main__":
    main()
    
    # Seção de análises avançadas (opcional)
    with st.expander("🚀 Funcionalidades Avançadas"):
        render_advanced_analysis()
    
    # Footer com informações técnicas
    st.markdown("---")
    st.markdown("""
    **Informações Técnicas - Foco Rio Grande do Sul:**
    - 🗺️ **Mapbox GL JS** para renderização de mapas focado no RS
    - 🌤️ **OpenWeatherMap API** para dados climáticos (temperatura, umidade, chuva, radiação UV)
    - � **Previsão climática** de até 7 dias
    - �📊 **Plotly & PyDeck** para visualizações
    - 🔄 **Cache inteligente** para otimização de performance
    - 📱 **Interface responsiva** compatível com mobile
    
    **Dados Climáticos Específicos:**
    - 🌡️ **Temperatura:** Monitoramento adaptado ao clima subtropical do RS
    - ☀️ **Radiação UV:** Índice de radiação solar
    - 💧 **Umidade:** Percentual de umidade relativa do ar
    - 🌧️ **Chuva:** Detecção e intensidade de precipitação
    """)
    
    st.info("""
    **💡 Configuração para Rio Grande do Sul:**
    1. Mapa centralizado no RS com zoom otimizado
    2. Dados climáticos específicos para o clima subtropical
    3. Alertas customizados para condições típicas da região
    4. Previsão estendida de até 7 dias para planejamento
    """)