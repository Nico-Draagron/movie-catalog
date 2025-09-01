"""
Script de teste para a Climate x Business Analytics API
Demonstra como usar todos os endpoints principais
"""

import requests
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any

# Configuração base da API
BASE_URL = "http://localhost:8000"
DATASET_NAME = None  # Será preenchido após listar datasets

def print_response(title: str, data: Any):
    """Imprime a resposta formatada"""
    print(f"\n{'='*60}")
    print(f"📊 {title}")
    print(f"{'='*60}")
    if isinstance(data, (dict, list)):
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(data)

def test_health():
    """Testa o endpoint de health check"""
    response = requests.get(f"{BASE_URL}/health")
    print_response("Health Check", response.json())
    return response.status_code == 200

def test_list_datasets():
    """Lista todos os datasets disponíveis"""
    global DATASET_NAME
    
    response = requests.get(f"{BASE_URL}/api/datasets")
    datasets = response.json()
    
    print_response("Datasets Disponíveis", datasets)
    
    if datasets:
        DATASET_NAME = datasets[0]['name']
        print(f"\n✅ Dataset selecionado para testes: {DATASET_NAME}")
        return True
    else:
        print("\n❌ Nenhum dataset encontrado!")
        return False

def test_get_kpis():
    """Obtém KPIs do negócio"""
    if not DATASET_NAME:
        return False
    
    # Teste sem filtros
    response = requests.get(f"{BASE_URL}/api/kpis/{DATASET_NAME}")
    print_response("KPIs Gerais", response.json())
    
    # Teste com filtros de data
    params = {
        "start_date": "2024-01-01",
        "end_date": "2024-12-31"
    }
    response = requests.get(f"{BASE_URL}/api/kpis/{DATASET_NAME}", params=params)
    print_response("KPIs de 2024", response.json())
    
    return response.status_code == 200

def test_climate_impacts():
    """Testa análise de impactos climáticos"""
    if not DATASET_NAME:
        return False
    
    # Configuração padrão
    response = requests.post(f"{BASE_URL}/api/impacts/{DATASET_NAME}")
    print_response("Impactos Climáticos (Limites Padrão)", response.json())
    
    # Configuração personalizada
    custom_config = {
        "heavy_rain_threshold": 60.0,
        "extreme_heat_threshold": 38.0,
        "strong_wind_threshold": 45.0
    }
    
    response = requests.post(
        f"{BASE_URL}/api/impacts/{DATASET_NAME}",
        json=custom_config
    )
    print_response("Impactos Climáticos (Limites Personalizados)", response.json())
    
    return response.status_code == 200

def test_insights():
    """Obtém insights automáticos"""
    if not DATASET_NAME:
        return False
    
    response = requests.get(f"{BASE_URL}/api/insights/{DATASET_NAME}")
    insights = response.json()
    
    print_response("Insights Automáticos", insights)
    
    # Destacar insights individuais
    if insights:
        print("\n📌 Insights Detalhados:")
        for i, insight in enumerate(insights, 1):
            print(f"\n{i}. Tipo: {insight['type']}")
            print(f"   Mensagem: {insight['message']}")
            if insight.get('value'):
                print(f"   Valor: {insight['value']:.2f}")
    
    return response.status_code == 200

def test_timeseries():
    """Testa dados de série temporal"""
    if not DATASET_NAME:
        return False
    
    # Teste com diferentes agregações
    aggregations = ["daily", "weekly", "monthly"]
    
    for agg in aggregations:
        params = {
            "climate_variable": "temp_media",
            "aggregation": agg
        }
        response = requests.get(
            f"{BASE_URL}/api/timeseries/{DATASET_NAME}",
            params=params
        )
        
        data = response.json()
        print(f"\n📈 Série Temporal - Agregação: {agg.upper()}")
        print(f"   Pontos de dados: {len(data['dates'])}")
        if data['dates']:
            print(f"   Período: {data['dates'][0]} a {data['dates'][-1]}")
            print(f"   Valor médio: R$ {sum(data['values'])/len(data['values']):.2f}")
    
    return response.status_code == 200

def test_correlations():
    """Testa análise de correlações"""
    if not DATASET_NAME:
        return False
    
    response = requests.get(f"{BASE_URL}/api/correlations/{DATASET_NAME}")
    correlations = response.json()
    
    print_response("Análise de Correlações", correlations)
    
    # Criar visualização simples das correlações
    if correlations:
        print("\n📊 Ranking de Correlações:")
        for corr in correlations[:5]:
            bar = "█" * int(abs(corr['correlation']) * 20)
            symbol = "➕" if corr['direction'] == "positive" else "➖"
            print(f"{symbol} {corr['variable']:20} {bar} {corr['correlation']:.3f}")
    
    return response.status_code == 200

def test_statistics():
    """Testa estatísticas descritivas"""
    if not DATASET_NAME:
        return False
    
    variables = ["valor", "temp_media", "precipitacao_total"]
    
    for var in variables:
        params = {"variable": var}
        response = requests.get(
            f"{BASE_URL}/api/statistics/{DATASET_NAME}",
            params=params
        )
        
        if response.status_code == 200:
            stats = response.json()
            print(f"\n📊 Estatísticas - {var.upper()}")
            print(f"   Média: {stats['mean']:.2f}")
            print(f"   Desvio Padrão: {stats['std']:.2f}")
            print(f"   Mínimo: {stats['min']:.2f}")
            print(f"   Máximo: {stats['max']:.2f}")
            print(f"   Mediana: {stats['50%']:.2f}")
    
    return True

def test_aggregations():
    """Testa agregações por categoria"""
    if not DATASET_NAME:
        return False
    
    group_by_options = ["dia_semana", "mes"]
    
    for group in group_by_options:
        params = {"group_by": group}
        response = requests.get(
            f"{BASE_URL}/api/aggregations/{DATASET_NAME}",
            params=params
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n📊 Agregação por {group.upper()}")
            print(f"   Grupos encontrados: {len(data)}")
            if data and len(data) > 0:
                print(f"   Exemplo: {data[0]}")
    
    return True

def test_comparison():
    """Testa comparação entre períodos"""
    if not DATASET_NAME:
        return False
    
    # Comparar primeiro e segundo semestre de 2024
    params = {
        "period1_start": "2024-01-01",
        "period1_end": "2024-06-30",
        "period2_start": "2024-07-01",
        "period2_end": "2024-12-31"
    }
    
    response = requests.get(
        f"{BASE_URL}/api/comparison/{DATASET_NAME}",
        params=params
    )
    
    if response.status_code == 200:
        comparison = response.json()
        print_response("Comparação de Períodos", comparison)
        
        # Resumo da comparação
        print("\n📊 Resumo da Comparação:")
        print(f"   Variação no valor total: {comparison['variation']['total_value_pct']:.1f}%")
        print(f"   Variação no valor médio: {comparison['variation']['avg_value_pct']:.1f}%")
        print(f"   Diferença de temperatura: {comparison['variation']['temperature_diff']:.1f}°C")
        print(f"   Diferença de precipitação: {comparison['variation']['precipitation_diff']:.1f}mm")
    
    return response.status_code == 200

def test_export():
    """Testa exportação de dados"""
    if not DATASET_NAME:
        return False
    
    # Teste exportação JSON
    params = {
        "format": "json",
        "start_date": "2024-01-01",
        "end_date": "2024-01-31"
    }
    
    response = requests.get(
        f"{BASE_URL}/api/export/{DATASET_NAME}",
        params=params
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n📥 Exportação JSON")
        print(f"   Registros exportados: {len(data)}")
        if data:
            print(f"   Primeiro registro: {data[0]}")
    
    # Teste exportação CSV
    params["format"] = "csv"
    response = requests.get(
        f"{BASE_URL}/api/export/{DATASET_NAME}",
        params=params
    )
    
    if response.status_code == 200:
        print(f"\n📥 Exportação CSV")
        print(f"   Status: OK")
        print(f"   Content-Type: {response.headers.get('content-type')}")
    
    return True

def run_all_tests():
    """Executa todos os testes"""
    print("\n" + "="*60)
    print("🚀 INICIANDO TESTES DA API")
    print("="*60)
    
    tests = [
        ("Health Check", test_health),
        ("Listar Datasets", test_list_datasets),
        ("KPIs", test_get_kpis),
        ("Impactos Climáticos", test_climate_impacts),
        ("Insights", test_insights),
        ("Séries Temporais", test_timeseries),
        ("Correlações", test_correlations),
        ("Estatísticas", test_statistics),
        ("Agregações", test_aggregations),
        ("Comparação de Períodos", test_comparison),
        ("Exportação", test_export)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n\n🧪 Testando: {test_name}")
        print("-" * 40)
        
        try:
            success = test_func()
            results.append((test_name, "✅ PASSOU" if success else "❌ FALHOU"))
        except Exception as e:
            print(f"\n❌ Erro no teste: {e}")
            results.append((test_name, f"❌ ERRO: {str(e)[:50]}"))
    
    # Resumo final
    print("\n\n" + "="*60)
    print("📊 RESUMO DOS TESTES")
    print("="*60)
    
    for test_name, result in results:
        print(f"{result:15} | {test_name}")
    
    success_count = sum(1 for _, r in results if "✅" in r)
    total_count = len(results)
    
    print("\n" + "-"*60)
    print(f"Total: {success_count}/{total_count} testes passaram")
    print("="*60)

if __name__ == "__main__":
    import time
    
    # Aguardar API iniciar (útil para Docker)
    print("⏳ Aguardando API iniciar...")
    time.sleep(2)
    
    try:
        # Verificar se API está rodando
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ API está online!")
            run_all_tests()
        else:
            print("❌ API retornou status incorreto")
    except requests.exceptions.ConnectionError:
        print(f"❌ Não foi possível conectar à API em {BASE_URL}")
        print("   Certifique-se de que o servidor está rodando:")
        print("   uvicorn main:app --reload --host 0.0.0.0 --port 8000")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")