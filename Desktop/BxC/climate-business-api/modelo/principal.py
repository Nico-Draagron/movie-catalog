# backend/main.py
"""
Backend FastAPI para Climate x Business Analytics
Gerencia dados climáticos, previsões e integração com modelo ML
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import asyncio
import aiohttp
import xarray as xr
import os
import joblib
from pathlib import Path
import logging
from enum import Enum

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Climate Business Analytics API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========================= CONFIGURAÇÕES =========================

class Config:
    # TODO: CONFIGURE AQUI O CAMINHO DO SEU MODELO TREINADO
    MODEL_PATH = "models/climate_sales_model.pkl"  # <-- ALTERE AQUI
    SCALER_PATH = "models/scaler.pkl"  # <-- SE TIVER SCALER
    
    # Diretórios
    DATA_DIR = Path("data")
    CACHE_DIR = DATA_DIR / "cache"
    NOMADS_DIR = DATA_DIR / "nomads"
    
    # NOMADS Config
    NOMADS_BASE_URL = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
    DEFAULT_CYCLE = "06"  # Ciclo padrão
    FORECAST_HOURS = list(range(1, 121))  # f001 até f120 (5 dias)
    
    # Thresholds para alertas
    ALERT_THRESHOLDS = {
        "precipitacao_forte": 20,  # mm
        "umidade_alta": 90,  # %
        "radiacao_alta": 3000,  # W/m²
        "temperatura_alta": 30,  # °C
        "vento_forte": 40,  # km/h
    }

# Criar diretórios necessários
for dir_path in [Config.DATA_DIR, Config.CACHE_DIR, Config.NOMADS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ========================= MODELOS PYDANTIC =========================

class AlertType(str, Enum):
    RISK = "risk"
    OPPORTUNITY = "opportunity"
    COMBINED = "combined"
    TREND = "trend"

class WeatherForecast(BaseModel):
    date: datetime
    hour: int
    temp_max: float
    temp_min: float
    temp_media: float
    umid_max: float
    umid_min: float
    umid_mediana: float
    precipitacao_total: float
    vento_vel_media: float
    radiacao_media: Optional[float] = None

class BusinessAlert(BaseModel):
    type: AlertType
    severity: str  # low, medium, high, critical
    title: str
    message: str
    forecast_date: datetime
    weather_conditions: Dict[str, float]
    expected_impact: float  # % de impacto esperado
    recommendations: List[str]

class PredictionRequest(BaseModel):
    start_date: str
    end_date: Optional[str] = None
    include_weather_forecast: bool = True

class PredictionResponse(BaseModel):
    predictions: List[Dict[str, Any]]
    alerts: List[BusinessAlert]
    summary: Dict[str, Any]

# ========================= SERVIÇOS =========================

class NOMADSService:
    """Serviço para baixar e processar dados do NOMADS GFS"""
    
    @staticmethod
    async def fetch_gfs_data(date: datetime, cycle: str = "06", forecast_hour: int = 1):
        """
        Baixa dados GFS do NOMADS
        """
        date_str = date.strftime("%Y%m%d")
        hour_str = f"f{forecast_hour:03d}"
        
        # Parâmetros que queremos
        params = {
            "file": f"gfs.t{cycle}z.pgrb2.0p25.{hour_str}",
            "lev_2_m_above_ground": "on",
            "lev_10_m_above_ground": "on",
            "lev_surface": "on",
            "var_TMP": "on",  # Temperatura
            "var_RH": "on",   # Umidade relativa
            "var_APCP": "on", # Precipitação
            "var_UGRD": "on", # Vento U
            "var_VGRD": "on", # Vento V
            "var_DSWRF": "on", # Radiação solar
            "subregion": "",
            "leftlon": "-60",  # Brasil
            "rightlon": "-30",
            "toplat": "5",
            "bottomlat": "-35",
            "dir": f"/gfs.{date_str}/{cycle}/atmos"
        }
        
        url = Config.NOMADS_BASE_URL
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.read()
                        
                        # Salvar em cache
                        cache_file = Config.NOMADS_DIR / f"gfs_{date_str}_{cycle}_{hour_str}.grib2"
                        cache_file.write_bytes(data)
                        
                        logger.info(f"Downloaded GFS data: {cache_file.name}")
                        return cache_file
                    else:
                        logger.error(f"Failed to download GFS data: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error downloading GFS data: {e}")
            return None
    
    @staticmethod
    async def process_gfs_file(file_path: Path) -> pd.DataFrame:
        """
        Processa arquivo GRIB2 e extrai variáveis meteorológicas
        """
        try:
            ds = xr.open_dataset(file_path, engine='cfgrib')
            
            # Extrair variáveis (ajustar conforme estrutura real do GRIB)
            data = {
                'temp': ds['t2m'].values if 't2m' in ds else ds['TMP'].values,
                'humidity': ds['rh'].values if 'rh' in ds else ds['RH'].values,
                'precipitation': ds['tp'].values if 'tp' in ds else ds['APCP'].values,
                'u_wind': ds['u10'].values if 'u10' in ds else ds['UGRD'].values,
                'v_wind': ds['v10'].values if 'v10' in ds else ds['VGRD'].values,
                'radiation': ds['dswrf'].values if 'dswrf' in ds else ds['DSWRF'].values,
            }
            
            # Calcular velocidade do vento
            wind_speed = np.sqrt(data['u_wind']**2 + data['v_wind']**2)
            
            # Criar DataFrame agregado por região (simplificado)
            df = pd.DataFrame({
                'temp_media': np.mean(data['temp'] - 273.15),  # Converter K para C
                'temp_max': np.max(data['temp'] - 273.15),
                'temp_min': np.min(data['temp'] - 273.15),
                'umid_mediana': np.median(data['humidity']),
                'umid_max': np.max(data['humidity']),
                'umid_min': np.min(data['humidity']),
                'precipitacao_total': np.sum(data['precipitation']),
                'vento_vel_media': np.mean(wind_speed * 3.6),  # m/s para km/h
                'radiacao_media': np.mean(data['radiation']),
            }, index=[0])
            
            return df
            
        except Exception as e:
            logger.error(f"Error processing GRIB file: {e}")
            return pd.DataFrame()

class MLModelService:
    """Serviço para previsões usando modelo ML"""
    
    def __init__(self):
        self.model = None
        self.scaler = None
        self.load_model()
    
    def load_model(self):
        """Carrega modelo e scaler salvos"""
        try:
            if os.path.exists(Config.MODEL_PATH):
                self.model = joblib.load(Config.MODEL_PATH)
                logger.info(f"Model loaded from {Config.MODEL_PATH}")
            else:
                logger.warning(f"Model not found at {Config.MODEL_PATH}")
                # TODO: Implementar modelo padrão ou treinar novo
                
            if os.path.exists(Config.SCALER_PATH):
                self.scaler = joblib.load(Config.SCALER_PATH)
                logger.info(f"Scaler loaded from {Config.SCALER_PATH}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
    
    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """
        Realiza previsão com o modelo
        """
        if self.model is None:
            # Simulação se não houver modelo
            logger.warning("Using simulated predictions (no model loaded)")
            base_value = 10000
            
            # Simular impacto do clima
            impact = 0
            if 'precipitacao_total' in features.columns:
                impact -= features['precipitacao_total'].values * 50
            if 'temp_media' in features.columns:
                temp_optimal = 25
                impact -= np.abs(features['temp_media'].values - temp_optimal) * 100
            if 'radiacao_media' in features.columns:
                impact += features['radiacao_media'].values * 0.01
                
            return base_value + impact
        
        # Usar modelo real
        if self.scaler:
            features_scaled = self.scaler.transform(features)
        else:
            features_scaled = features
            
        predictions = self.model.predict(features_scaled)
        return predictions

class AlertService:
    """Serviço para gerar alertas de negócio baseados no clima"""
    
    @staticmethod
    def analyze_weather_impact(weather_data: pd.DataFrame, predictions: np.ndarray) -> List[BusinessAlert]:
        """
        Analisa condições climáticas e gera alertas
        """
        alerts = []
        
        for idx, row in weather_data.iterrows():
            # Alerta de chuva forte
            if row.get('precipitacao_total', 0) > Config.ALERT_THRESHOLDS['precipitacao_forte']:
                alerts.append(BusinessAlert(
                    type=AlertType.RISK,
                    severity="high",
                    title="⚠️ Alerta de Risco: Chuva Forte Prevista",
                    message=f"Previsão de chuva de {row['precipitacao_total']:.1f}mm pode reduzir vendas em até 15%",
                    forecast_date=row.get('date', datetime.now()),
                    weather_conditions={
                        "precipitacao": row['precipitacao_total'],
                        "umidade": row.get('umid_mediana', 0)
                    },
                    expected_impact=-15.0,
                    recommendations=[
                        "Reforçar campanhas de delivery",
                        "Intensificar vendas online",
                        "Preparar promoções para atrair clientes"
                    ]
                ))
            
            # Alerta de oportunidade - dia ensolarado
            if (row.get('radiacao_media', 0) > Config.ALERT_THRESHOLDS['radiacao_alta'] and 
                row.get('precipitacao_total', 0) < 1):
                alerts.append(BusinessAlert(
                    type=AlertType.OPPORTUNITY,
                    severity="medium",
                    title="☀️ Oportunidade: Dia Ensolarado",
                    message=f"Alta radiação solar ({row['radiacao_media']:.0f} W/m²) pode aumentar fluxo em loja física",
                    forecast_date=row.get('date', datetime.now()),
                    weather_conditions={
                        "radiacao": row['radiacao_media'],
                        "temperatura": row.get('temp_media', 0)
                    },
                    expected_impact=8.0,
                    recommendations=[
                        "Aumentar equipe de atendimento",
                        "Preparar promoções rápidas",
                        "Garantir estoque de produtos sazonais"
                    ]
                ))
            
            # Alerta combinado - chuva + alta umidade
            if (row.get('precipitacao_total', 0) > 10 and 
                row.get('umid_mediana', 0) > Config.ALERT_THRESHOLDS['umidade_alta']):
                alerts.append(BusinessAlert(
                    type=AlertType.COMBINED,
                    severity="critical",
                    title="📉 Alerta Crítico: Condições Adversas Combinadas",
                    message="Chuva + alta umidade = risco elevado de queda nas vendas",
                    forecast_date=row.get('date', datetime.now()),
                    weather_conditions={
                        "precipitacao": row['precipitacao_total'],
                        "umidade": row['umid_mediana']
                    },
                    expected_impact=-25.0,
                    recommendations=[
                        "Ativar plano de contingência",
                        "Focar 100% em vendas digitais",
                        "Considerar fechamento temporário de lojas físicas",
                        "Preparar comunicação com clientes"
                    ]
                ))
        
        return alerts

# Instanciar serviços
nomads_service = NOMADSService()
ml_service = MLModelService()
alert_service = AlertService()

# ========================= ENDPOINTS =========================

@app.get("/")
async def root():
    return {
        "message": "Climate Business Analytics API",
        "version": "1.0.0",
        "endpoints": {
            "forecast": "/api/forecast",
            "predict": "/api/predict",
            "alerts": "/api/alerts",
            "update_nomads": "/api/update-nomads"
        }
    }

@app.post("/api/predict", response_model=PredictionResponse)
async def predict_sales(request: PredictionRequest):
    """
    Endpoint para previsão de vendas baseada em dados climáticos
    """
    try:
        # Parse dates
        start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
        end_date = datetime.strptime(request.end_date, "%Y-%m-%d") if request.end_date else start_date + timedelta(days=5)
        
        # Criar range de datas
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        predictions_list = []
        all_alerts = []
        
        for date in date_range:
            # Buscar dados meteorológicos (cache ou NOMADS)
            weather_file = Config.NOMADS_DIR / f"gfs_{date.strftime('%Y%m%d')}_06_f024.grib2"
            
            if not weather_file.exists() and request.include_weather_forecast:
                # Baixar dados se não existirem
                weather_file = await nomads_service.fetch_gfs_data(date, "06", 24)
            
            if weather_file and weather_file.exists():
                # Processar dados meteorológicos
                weather_df = await nomads_service.process_gfs_file(weather_file)
                weather_df['date'] = date
                
                # Fazer previsão
                prediction = ml_service.predict(weather_df)
                
                # Gerar alertas
                alerts = alert_service.analyze_weather_impact(weather_df, prediction)
                all_alerts.extend(alerts)
                
                predictions_list.append({
                    "date": date.isoformat(),
                    "predicted_value": float(prediction[0]) if isinstance(prediction, np.ndarray) else float(prediction),
                    "weather": weather_df.iloc[0].to_dict() if not weather_df.empty else {}
                })
            else:
                # Usar valores padrão se não houver dados
                predictions_list.append({
                    "date": date.isoformat(),
                    "predicted_value": 10000.0,  # Valor padrão
                    "weather": {}
                })
        
        # Calcular sumário
        summary = {
            "total_predicted": sum(p["predicted_value"] for p in predictions_list),
            "average_predicted": np.mean([p["predicted_value"] for p in predictions_list]),
            "min_predicted": min(p["predicted_value"] for p in predictions_list),
            "max_predicted": max(p["predicted_value"] for p in predictions_list),
            "total_alerts": len(all_alerts),
            "critical_alerts": len([a for a in all_alerts if a.severity == "critical"])
        }
        
        return PredictionResponse(
            predictions=predictions_list,
            alerts=all_alerts,
            summary=summary
        )
        
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/alerts")
async def get_current_alerts():
    """
    Retorna alertas atuais baseados nas últimas previsões
    """
    try:
        # Buscar última previsão disponível
        today = datetime.now()
        weather_file = Config.NOMADS_DIR / f"gfs_{today.strftime('%Y%m%d')}_06_f024.grib2"
        
        if not weather_file.exists():
            weather_file = await nomads_service.fetch_gfs_data(today, "06", 24)
        
        if weather_file and weather_file.exists():
            weather_df = await nomads_service.process_gfs_file(weather_file)
            weather_df['date'] = today
            
            prediction = ml_service.predict(weather_df)
            alerts = alert_service.analyze_weather_impact(weather_df, prediction)
            
            return {
                "alerts": alerts,
                "generated_at": datetime.now().isoformat()
            }
        else:
            return {
                "alerts": [],
                "message": "No weather data available"
            }
            
    except Exception as e:
        logger.error(f"Alert generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/update-nomads")
async def update_nomads_data(background_tasks: BackgroundTasks):
    """
    Atualiza dados do NOMADS em background
    """
    async def update_task():
        today = datetime.now()
        for hour in Config.FORECAST_HOURS[:24]:  # Primeiras 24 horas
            await nomads_service.fetch_gfs_data(today, Config.DEFAULT_CYCLE, hour)
            await asyncio.sleep(1)  # Rate limiting
    
    background_tasks.add_task(update_task)
    return {"message": "NOMADS update started in background"}

@app.get("/api/health")
async def health_check():
    """
    Health check do sistema
    """
    return {
        "status": "healthy",
        "model_loaded": ml_service.model is not None,
        "data_dir_exists": Config.DATA_DIR.exists(),
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)