# ================================
# ARQUIVO DE CONFIGURAÇÃO - EXEMPLO
# ================================

# Copie este arquivo para config.py e preencha com suas credenciais reais

# 🗺️ MAPBOX CONFIGURATION
# Obtenha sua chave em: https://account.mapbox.com/access-tokens/
MAPBOX_TOKEN = "sk.eyJ1Ijoibmljb2Fsc2ZyYW5jYSIsImEiOiJjbWVuZW9tMngxM3IwMm5vcnE2M2xmNTgyIn0.gOmfCxwFxeSWd1cdBVqDXg"

# 🌤️ OPENWEATHERMAP CONFIGURATION  
# Obtenha sua chave em: https://openweathermap.org/api
OPENWEATHER_API_KEY = "3637f65eb659563e55ff7eae810d8889"


# 🗄️ DATABASE CONFIGURATION (Opcional)
# Para integração com banco de dados próprio
DATABASE_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "geoanalytics",
    "username": "seu_usuario",
    "password": "sua_senha"
}

# 📧 EMAIL ALERTS CONFIGURATION (Opcional)
# Para envio de alertas automáticos
EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email": "seu_email@gmail.com",
    "password": "sua_senha_de_app"
}

# 🔔 WEBHOOK CONFIGURATION (Opcional)
# Para receber notificações em tempo real
WEBHOOK_URLS = {
    "slack": "https://hooks.slack.com/services/...",
    "discord": "https://discord.com/api/webhooks/...",
    "teams": "https://outlook.office.com/webhook/..."
}

# ⚙️ APPLICATION SETTINGS
APP_SETTINGS = {
    "debug_mode": False,
    "cache_timeout": 3600,  # 1 hora em segundos
    "max_api_calls_per_hour": 1000,
    "default_zoom_level": 4,
    "default_center": {"lat": -15.7942, "lon": -47.8822},  # Brasília
    "update_interval_minutes": 15
}

# 🎨 THEME CONFIGURATION
THEME_CONFIG = {
    "primary_color": "#1f77b4",
    "background_color": "#ffffff",
    "secondary_color": "#ff7f0e",
    "text_color": "#262730",
    "font": "sans-serif"
}

# 🏢 BUSINESS CATEGORIES
BUSINESS_CATEGORIES = [
    "Varejo",
    "Atacado", 
    "Serviços",
    "Alimentação",
    "Industrial",
    "Logística",
    "Agronegócio",
    "Tecnologia"
]

# ⚠️ RISK THRESHOLDS
RISK_THRESHOLDS = {
    "temperature_extreme": {"min": 5, "max": 40},  # Celsius
    "wind_speed_high": 15,  # m/s
    "rain_heavy": 10,  # mm/h
    "humidity_extreme": {"min": 20, "max": 85}  # %
}

# 📊 MAPBOX STYLES
MAPBOX_STYLES = {
    "Streets": "mapbox://styles/mapbox/streets-v11",
    "Satellite": "mapbox://styles/mapbox/satellite-v9", 
    "Dark": "mapbox://styles/mapbox/dark-v10",
    "Light": "mapbox://styles/mapbox/light-v10",
    "Outdoors": "mapbox://styles/mapbox/outdoors-v11",
    "Navigation": "mapbox://styles/mapbox/navigation-day-v1"
}

# 🔄 AUTO-UPDATE SETTINGS
AUTO_UPDATE = {
    "enabled": True,
    "weather_interval": 15,  # minutos
    "business_data_interval": 60,  # minutos
    "risk_analysis_interval": 30  # minutos
}

# ================================
# FUNÇÃO DE VALIDAÇÃO
# ================================

def validate_config():
    """Validar se todas as configurações necessárias estão presentes"""
    required_keys = [
        MAPBOX_TOKEN,
        OPENWEATHER_API_KEY
    ]
    
    missing_keys = []
    for key in required_keys:
        if not key or "sua_chave" in key:
            missing_keys.append(key)
    
    if missing_keys:
        raise ValueError(f"Configurações obrigatórias não encontradas: {missing_keys}")
    
    return True

# ================================
# EXEMPLO DE USO
# ================================

if __name__ == "__main__":
    try:
        validate_config()
        print("✅ Configuração validada com sucesso!")
    except ValueError as e:
        print(f"❌ Erro na configuração: {e}")