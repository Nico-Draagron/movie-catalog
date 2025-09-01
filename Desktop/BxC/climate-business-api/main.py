"""
Climate x Business Analytics - Backend API
FastAPI backend para análise de impacto climático nos negócios
"""

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime, date, timedelta
from enum import Enum
import pandas as pd
import numpy as np
import os
import io
from functools import lru_cache
import json

# ======================== CONFIGURAÇÃO DA API ========================

app = FastAPI(
    title="Climate x Business Analytics API",
    description="API para análise do impacto climático no desempenho de negócios",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especifique os domínios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================== MODELOS PYDANTIC ========================

class DatasetInfo(BaseModel):
    """Informações sobre um dataset"""
    name: str
    records: int
    start_date: str
    end_date: str
    columns: List[str]
    
class KPIMetrics(BaseModel):
    """KPIs principais do negócio"""
    total_value: float
    average_daily_value: float
    yoy_variation: float
    extreme_events_days: int
    period: Dict[str, str]
    
class ClimateImpact(BaseModel):
    """Impacto de condições climáticas"""
    heavy_rain_impact: float = Field(description="Impacto percentual de chuva forte")
    extreme_heat_impact: float = Field(description="Impacto percentual de calor extremo")
    strong_wind_impact: float = Field(description="Impacto percentual de vento forte")
    affected_days: Dict[str, int] = Field(description="Número de dias afetados por cada condição")
    
class Insight(BaseModel):
    """Insight automático gerado"""
    type: str = Field(description="Tipo do insight: rain, temperature, wind, correlation")
    message: str
    value: Optional[float] = None
    
class CorrelationAnalysis(BaseModel):
    """Análise de correlação entre variáveis"""
    variable: str
    correlation: float
    direction: str = Field(description="positive ou negative")
    
class TimeSeriesData(BaseModel):
    """Dados para séries temporais"""
    dates: List[str]
    values: List[float]
    climate_variable: Optional[List[float]] = None
    moving_average_7d: Optional[List[float]] = None
    
class FilterParams(BaseModel):
    """Parâmetros de filtro"""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    min_temperature: Optional[float] = None
    max_temperature: Optional[float] = None
    max_precipitation: Optional[float] = None
    
class ExtremeConditionConfig(BaseModel):
    """Configuração para condições extremas"""
    heavy_rain_threshold: float = 50.0
    extreme_heat_threshold: float = 35.0
    strong_wind_threshold: float = 40.0

class ClimateVariable(str, Enum):
    """Variáveis climáticas disponíveis"""
    TEMP_MEDIA = "temp_media"
    TEMP_MAX = "temp_max"
    TEMP_MIN = "temp_min"
    PRECIPITACAO = "precipitacao_total"
    UMIDADE = "umid_mediana"
    RADIACAO = "rad_mediana"
    VENTO_VEL = "vento_vel_media"
    VENTO_RAJ = "vento_raj_max"

# ======================== FUNÇÕES AUXILIARES ========================

def load_datasets() -> Dict[str, pd.DataFrame]:
    """Carrega todos os datasets disponíveis"""
    datasets = {}
    datasets_path = os.path.join(os.path.dirname(__file__), 'datasets')
    
    if os.path.exists(datasets_path):
        for file in os.listdir(datasets_path):
            if file.endswith('.csv'):
                try:
                    file_path = os.path.join(datasets_path, file)
                    df = pd.read_csv(file_path)
                    
                    # Converter coluna de data
                    df['data'] = pd.to_datetime(df['data'])
                    
                    # Renomear coluna valores para valor
                    if 'valores' in df.columns:
                        df = df.rename(columns={'valores': 'valor'})
                    
                    # Filtrar apenas dados com valores não nulos
                    df = df.dropna(subset=['valor'])
                    
                    datasets[file] = df
                    
                except Exception as e:
                    print(f"Erro ao carregar {file}: {str(e)}")
    
    return datasets

@lru_cache()
def get_cached_datasets():
    """Retorna datasets em cache"""
    return load_datasets()

def calculate_climate_impact(df: pd.DataFrame, config: ExtremeConditionConfig) -> tuple:
    """Calcula o impacto das condições climáticas"""
    impacts = {}
    
    # Impacto da chuva forte
    df['chuva_forte'] = df['precipitacao_total'] > config.heavy_rain_threshold
    if df['chuva_forte'].any():
        normal_rain = df[~df['chuva_forte']]['valor'].mean()
        heavy_rain = df[df['chuva_forte']]['valor'].mean()
        impacts['chuva_forte'] = ((heavy_rain - normal_rain) / normal_rain) * 100
    else:
        impacts['chuva_forte'] = 0
    
    # Impacto do calor extremo
    df['calor_extremo'] = df['temp_max'] > config.extreme_heat_threshold
    if df['calor_extremo'].any():
        normal_temp = df[~df['calor_extremo']]['valor'].mean()
        extreme_heat = df[df['calor_extremo']]['valor'].mean()
        impacts['calor_extremo'] = ((extreme_heat - normal_temp) / normal_temp) * 100
    else:
        impacts['calor_extremo'] = 0
    
    # Impacto do vento forte
    df['vento_forte'] = df['vento_raj_max'] > config.strong_wind_threshold
    if df['vento_forte'].any():
        normal_wind = df[~df['vento_forte']]['valor'].mean()
        strong_wind = df[df['vento_forte']]['valor'].mean()
        impacts['vento_forte'] = ((strong_wind - normal_wind) / normal_wind) * 100
    else:
        impacts['vento_forte'] = 0
    
    return impacts, df

def generate_insights(df: pd.DataFrame, impacts: dict) -> List[Insight]:
    """Gera insights automáticos baseados nos dados"""
    insights = []
    
    # Insight sobre chuva
    if impacts['chuva_forte'] != 0:
        direction = "queda" if impacts['chuva_forte'] < 0 else "aumento"
        insights.append(Insight(
            type="rain",
            message=f"Dias com chuva acima de 50mm tiveram em média {direction} de {abs(impacts['chuva_forte']):.1f}% no valor.",
            value=impacts['chuva_forte']
        ))
    
    # Insight sobre temperatura
    if impacts['calor_extremo'] != 0:
        direction = "reduziram" if impacts['calor_extremo'] < 0 else "aumentaram"
        insights.append(Insight(
            type="temperature",
            message=f"Temperaturas acima de 35°C {direction} o valor em {abs(impacts['calor_extremo']):.1f}% em média.",
            value=impacts['calor_extremo']
        ))
    
    # Correlação mais forte
    climate_vars = ['temp_media', 'precipitacao_total', 'umid_mediana', 'rad_mediana', 'vento_vel_media']
    correlations = {}
    for var in climate_vars:
        if var in df.columns:
            corr_value = df[['valor', var]].corr().iloc[0, 1]
            if not pd.isna(corr_value):
                correlations[var] = abs(corr_value)
    
    if correlations:
        most_correlated = max(correlations, key=correlations.get)
        var_names = {
            'temp_media': 'temperatura média',
            'precipitacao_total': 'precipitação',
            'umid_mediana': 'umidade',
            'rad_mediana': 'radiação solar',
            'vento_vel_media': 'velocidade do vento'
        }
        insights.append(Insight(
            type="correlation",
            message=f"A variável climática mais correlacionada com o valor foi {var_names.get(most_correlated, most_correlated)} (r={correlations[most_correlated]:.3f}).",
            value=correlations[most_correlated]
        ))
    
    return insights

def apply_filters(df: pd.DataFrame, filters: FilterParams) -> pd.DataFrame:
    """Aplica filtros ao DataFrame"""
    df_filtered = df.copy()
    
    if filters.start_date:
        df_filtered = df_filtered[df_filtered['data'] >= pd.Timestamp(filters.start_date)]
    
    if filters.end_date:
        df_filtered = df_filtered[df_filtered['data'] <= pd.Timestamp(filters.end_date)]
    
    if filters.min_temperature is not None:
        df_filtered = df_filtered[df_filtered['temp_media'] >= filters.min_temperature]
    
    if filters.max_temperature is not None:
        df_filtered = df_filtered[df_filtered['temp_media'] <= filters.max_temperature]
    
    if filters.max_precipitation is not None:
        df_filtered = df_filtered[df_filtered['precipitacao_total'] <= filters.max_precipitation]
    
    return df_filtered

# ======================== ENDPOINTS ========================

@app.get("/", tags=["Root"])
async def root():
    """Endpoint raiz com informações da API"""
    return {
        "api": "Climate x Business Analytics",
        "version": "1.0.0",
        "documentation": "/docs",
        "endpoints": {
            "datasets": "/api/datasets",
            "kpis": "/api/kpis/{dataset_name}",
            "impacts": "/api/impacts/{dataset_name}",
            "insights": "/api/insights/{dataset_name}",
            "timeseries": "/api/timeseries/{dataset_name}",
            "correlations": "/api/correlations/{dataset_name}"
        }
    }

@app.get("/api/datasets", response_model=List[DatasetInfo], tags=["Datasets"])
async def get_datasets():
    """Lista todos os datasets disponíveis"""
    datasets = get_cached_datasets()
    
    if not datasets:
        raise HTTPException(status_code=404, detail="Nenhum dataset encontrado")
    
    dataset_list = []
    for name, df in datasets.items():
        info = DatasetInfo(
            name=name,
            records=len(df),
            start_date=df['data'].min().strftime('%Y-%m-%d'),
            end_date=df['data'].max().strftime('%Y-%m-%d'),
            columns=df.columns.tolist()
        )
        dataset_list.append(info)
    
    return dataset_list

@app.get("/api/datasets/{dataset_name}/data", tags=["Datasets"])
async def get_dataset_data(
    dataset_name: str,
    start_date: Optional[date] = Query(None, description="Data inicial"),
    end_date: Optional[date] = Query(None, description="Data final"),
    limit: Optional[int] = Query(None, description="Limitar número de registros")
):
    """Retorna os dados de um dataset específico"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros de data
    if start_date:
        df = df[df['data'] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df['data'] <= pd.Timestamp(end_date)]
    
    # Limitar registros
    if limit:
        df = df.head(limit)
    
    # Converter para JSON
    df['data'] = df['data'].dt.strftime('%Y-%m-%d')
    
    return df.to_dict(orient='records')

@app.get("/api/kpis/{dataset_name}", response_model=KPIMetrics, tags=["Análises"])
async def get_kpis(
    dataset_name: str,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Calcula KPIs principais do negócio"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Calcular KPIs
    total_value = df_filtered['valor'].sum()
    avg_daily_value = df_filtered['valor'].mean()
    
    # Calcular YoY
    current_year = df_filtered['data'].dt.year.max()
    yoy = 0.0
    if current_year > df_filtered['data'].dt.year.min():
        current_year_value = df_filtered[df_filtered['data'].dt.year == current_year]['valor'].sum()
        previous_year_value = df_filtered[df_filtered['data'].dt.year == current_year-1]['valor'].sum()
        if previous_year_value > 0:
            yoy = ((current_year_value/previous_year_value) - 1) * 100
    
    # Contar eventos extremos
    config = ExtremeConditionConfig()
    _, df_with_extremes = calculate_climate_impact(df_filtered, config)
    extreme_events = (
        df_with_extremes['chuva_forte'].sum() +
        df_with_extremes['calor_extremo'].sum() +
        df_with_extremes['vento_forte'].sum()
    )
    
    return KPIMetrics(
        total_value=total_value,
        average_daily_value=avg_daily_value,
        yoy_variation=yoy,
        extreme_events_days=int(extreme_events),
        period={
            "start": df_filtered['data'].min().strftime('%Y-%m-%d'),
            "end": df_filtered['data'].max().strftime('%Y-%m-%d')
        }
    )

@app.post("/api/impacts/{dataset_name}", response_model=ClimateImpact, tags=["Análises"])
async def get_climate_impacts(
    dataset_name: str,
    config: ExtremeConditionConfig = ExtremeConditionConfig(),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Calcula o impacto das condições climáticas extremas"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Calcular impactos
    impacts, df_with_extremes = calculate_climate_impact(df_filtered, config)
    
    return ClimateImpact(
        heavy_rain_impact=impacts['chuva_forte'],
        extreme_heat_impact=impacts['calor_extremo'],
        strong_wind_impact=impacts['vento_forte'],
        affected_days={
            "heavy_rain": int(df_with_extremes['chuva_forte'].sum()),
            "extreme_heat": int(df_with_extremes['calor_extremo'].sum()),
            "strong_wind": int(df_with_extremes['vento_forte'].sum())
        }
    )

@app.get("/api/insights/{dataset_name}", response_model=List[Insight], tags=["Análises"])
async def get_insights(
    dataset_name: str,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Gera insights automáticos baseados nos dados"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Calcular impactos e gerar insights
    config = ExtremeConditionConfig()
    impacts, _ = calculate_climate_impact(df_filtered, config)
    insights = generate_insights(df_filtered, impacts)
    
    return insights

@app.get("/api/timeseries/{dataset_name}", response_model=TimeSeriesData, tags=["Visualizações"])
async def get_timeseries(
    dataset_name: str,
    climate_variable: ClimateVariable = ClimateVariable.TEMP_MEDIA,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    aggregation: str = Query("daily", description="daily, weekly, monthly")
):
    """Retorna dados de série temporal para visualização"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Agregação
    if aggregation == "weekly":
        df_filtered = df_filtered.resample('W', on='data').agg({
            'valor': 'mean',
            climate_variable.value: 'mean'
        }).reset_index()
    elif aggregation == "monthly":
        df_filtered = df_filtered.resample('M', on='data').agg({
            'valor': 'mean',
            climate_variable.value: 'mean'
        }).reset_index()
    
    # Calcular média móvel 7 dias
    df_filtered['valor_ma7'] = df_filtered['valor'].rolling(window=7, min_periods=1).mean()
    
    return TimeSeriesData(
        dates=df_filtered['data'].dt.strftime('%Y-%m-%d').tolist(),
        values=df_filtered['valor'].tolist(),
        climate_variable=df_filtered[climate_variable.value].tolist() if climate_variable.value in df_filtered.columns else None,
        moving_average_7d=df_filtered['valor_ma7'].tolist()
    )

@app.get("/api/correlations/{dataset_name}", response_model=List[CorrelationAnalysis], tags=["Análises"])
async def get_correlations(
    dataset_name: str,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Analisa correlações entre variáveis climáticas e valor do negócio"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Calcular correlações
    climate_vars = ['temp_media', 'temp_max', 'temp_min', 'precipitacao_total', 
                   'umid_mediana', 'rad_mediana', 'vento_vel_media']
    
    correlations = []
    for var in climate_vars:
        if var in df_filtered.columns:
            corr_value = df_filtered[['valor', var]].corr().iloc[0, 1]
            if not pd.isna(corr_value):
                correlations.append(CorrelationAnalysis(
                    variable=var,
                    correlation=corr_value,
                    direction="positive" if corr_value > 0 else "negative"
                ))
    
    # Ordenar por correlação absoluta
    correlations.sort(key=lambda x: abs(x.correlation), reverse=True)
    
    return correlations

@app.get("/api/statistics/{dataset_name}", tags=["Análises"])
async def get_statistics(
    dataset_name: str,
    variable: Optional[str] = Query("valor", description="Variável para análise"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Retorna estatísticas descritivas de uma variável"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    if variable not in df_filtered.columns:
        raise HTTPException(status_code=400, detail=f"Variável '{variable}' não encontrada no dataset")
    
    stats = df_filtered[variable].describe()
    
    return {
        "variable": variable,
        "count": int(stats['count']),
        "mean": float(stats['mean']),
        "std": float(stats['std']),
        "min": float(stats['min']),
        "25%": float(stats['25%']),
        "50%": float(stats['50%']),
        "75%": float(stats['75%']),
        "max": float(stats['max']),
        "null_count": int(df_filtered[variable].isnull().sum())
    }

@app.get("/api/aggregations/{dataset_name}", tags=["Análises"])
async def get_aggregations(
    dataset_name: str,
    group_by: str = Query("dia_semana", description="Campo para agrupamento"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Retorna agregações por categoria"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Adicionar colunas de agrupamento se não existirem
    if group_by == "dia_semana" and 'dia_semana' not in df_filtered.columns:
        df_filtered['dia_semana'] = df_filtered['data'].dt.day_name()
    elif group_by == "mes":
        df_filtered['mes'] = df_filtered['data'].dt.month
    elif group_by == "ano":
        df_filtered['ano'] = df_filtered['data'].dt.year
    
    if group_by not in df_filtered.columns:
        raise HTTPException(status_code=400, detail=f"Campo '{group_by}' não disponível para agrupamento")
    
    # Fazer agregação
    result = df_filtered.groupby(group_by).agg({
        'valor': ['mean', 'sum', 'count'],
        'temp_media': 'mean',
        'precipitacao_total': 'mean'
    }).round(2)
    
    # Formatar resultado
    result.columns = ['_'.join(col).strip() for col in result.columns]
    result = result.reset_index()
    
    return result.to_dict(orient='records')

@app.get("/api/export/{dataset_name}", tags=["Export"])
async def export_data(
    dataset_name: str,
    format: str = Query("csv", description="Formato de exportação: csv ou json"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None)
):
    """Exporta dados filtrados em CSV ou JSON"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Aplicar filtros
    filters = FilterParams(start_date=start_date, end_date=end_date)
    df_filtered = apply_filters(df, filters)
    
    # Converter data para string
    df_filtered['data'] = df_filtered['data'].dt.strftime('%Y-%m-%d')
    
    if format.lower() == "csv":
        # Retornar como CSV
        stream = io.StringIO()
        df_filtered.to_csv(stream, index=False)
        response = StreamingResponse(
            io.StringIO(stream.getvalue()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={dataset_name}_export.csv"}
        )
        return response
    else:
        # Retornar como JSON
        return df_filtered.to_dict(orient='records')

@app.get("/api/comparison/{dataset_name}", tags=["Análises"])
async def compare_periods(
    dataset_name: str,
    period1_start: date = Query(..., description="Início do período 1"),
    period1_end: date = Query(..., description="Fim do período 1"),
    period2_start: date = Query(..., description="Início do período 2"),
    period2_end: date = Query(..., description="Fim do período 2")
):
    """Compara métricas entre dois períodos"""
    datasets = get_cached_datasets()
    
    if dataset_name not in datasets:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset_name}' não encontrado")
    
    df = datasets[dataset_name].copy()
    
    # Filtrar períodos
    period1_df = df[(df['data'] >= pd.Timestamp(period1_start)) & 
                    (df['data'] <= pd.Timestamp(period1_end))]
    period2_df = df[(df['data'] >= pd.Timestamp(period2_start)) & 
                    (df['data'] <= pd.Timestamp(period2_end))]
    
    # Calcular métricas para cada período
    comparison = {
        "period1": {
            "start": period1_start.isoformat(),
            "end": period1_end.isoformat(),
            "total_value": float(period1_df['valor'].sum()),
            "avg_value": float(period1_df['valor'].mean()),
            "avg_temperature": float(period1_df['temp_media'].mean()),
            "total_precipitation": float(period1_df['precipitacao_total'].sum()),
            "days": len(period1_df)
        },
        "period2": {
            "start": period2_start.isoformat(),
            "end": period2_end.isoformat(),
            "total_value": float(period2_df['valor'].sum()),
            "avg_value": float(period2_df['valor'].mean()),
            "avg_temperature": float(period2_df['temp_media'].mean()),
            "total_precipitation": float(period2_df['precipitacao_total'].sum()),
            "days": len(period2_df)
        },
        "variation": {
            "total_value_pct": ((period2_df['valor'].sum() / period1_df['valor'].sum() - 1) * 100) if period1_df['valor'].sum() > 0 else 0,
            "avg_value_pct": ((period2_df['valor'].mean() / period1_df['valor'].mean() - 1) * 100) if period1_df['valor'].mean() > 0 else 0,
            "temperature_diff": float(period2_df['temp_media'].mean() - period1_df['temp_media'].mean()),
            "precipitation_diff": float(period2_df['precipitacao_total'].sum() - period1_df['precipitacao_total'].sum())
        }
    }
    
    return comparison

# ======================== HEALTH CHECK ========================

@app.get("/health", tags=["System"])
async def health_check():
    """Verifica o status da API"""
    datasets = get_cached_datasets()
    return {
        "status": "healthy",
        "datasets_loaded": len(datasets),
        "timestamp": datetime.now().isoformat()
    }

# ======================== MAIN ========================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)