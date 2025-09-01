# Climate x Business Analytics API - Makefile
.PHONY: help install run test docker-build docker-up docker-down clean

# Variáveis
PYTHON = python3
PIP = pip3
DOCKER = docker
DOCKER_COMPOSE = docker-compose
API_PORT = 8000
API_HOST = 0.0.0.0

# Default target
help:
	@echo "╔═══════════════════════════════════════════════════════════════╗"
	@echo "║     Climate x Business Analytics API - Comandos              ║"
	@echo "╠═══════════════════════════════════════════════════════════════╣"
	@echo "║ make install        - Instala dependências Python            ║"
	@echo "║ make run            - Executa API localmente                 ║"
	@echo "║ make run-dev        - Executa API em modo desenvolvimento    ║"
	@echo "║ make test           - Executa testes da API                  ║"
	@echo "║ make format         - Formata código Python                  ║"
	@echo "║ make lint           - Verifica qualidade do código           ║"
	@echo "║ make docker-build   - Constrói imagem Docker                 ║"
	@echo "║ make docker-up      - Inicia containers Docker               ║"
	@echo "║ make docker-down    - Para containers Docker                 ║"
	@echo "║ make docker-logs    - Mostra logs dos containers             ║"
	@echo "║ make docker-restart - Reinicia containers                    ║"
	@echo "║ make clean          - Remove arquivos temporários            ║"
	@echo "║ make setup-datasets - Cria pasta datasets com exemplo        ║"
	@echo "╚═══════════════════════════════════════════════════════════════╝"

# Instalação de dependências
install:
	@echo "📦 Instalando dependências..."
	$(PIP) install -r requirements.txt
	@echo "✅ Dependências instaladas com sucesso!"

# Executar API localmente
run:
	@echo "🚀 Iniciando API em http://$(API_HOST):$(API_PORT)"
	@echo "📚 Documentação disponível em http://$(API_HOST):$(API_PORT)/docs"
	uvicorn main:app --host $(API_HOST) --port $(API_PORT) --workers 4

# Executar em modo desenvolvimento
run-dev:
	@echo "🔧 Iniciando API em modo desenvolvimento..."
	@echo "📚 Documentação disponível em http://$(API_HOST):$(API_PORT)/docs"
	uvicorn main:app --reload --host $(API_HOST) --port $(API_PORT)

# Executar testes
test:
	@echo "🧪 Executando testes da API..."
	$(PYTHON) test_api.py

# Formatar código
format:
	@echo "🎨 Formatando código Python..."
	black main.py test_api.py
	isort main.py test_api.py
	@echo "✅ Código formatado!"

# Verificar qualidade do código
lint:
	@echo "🔍 Verificando qualidade do código..."
	flake8 main.py test_api.py --max-line-length=100
	pylint main.py test_api.py
	@echo "✅ Verificação concluída!"

# Docker - Construir imagem
docker-build:
	@echo "🐳 Construindo imagem Docker..."
	$(DOCKER_COMPOSE) build
	@echo "✅ Imagem construída com sucesso!"

# Docker - Iniciar containers
docker-up:
	@echo "🐳 Iniciando containers..."
	$(DOCKER_COMPOSE) up -d
	@echo "✅ Containers iniciados!"
	@echo "📊 API disponível em http://localhost:$(API_PORT)"
	@echo "📈 Grafana disponível em http://localhost:3000 (admin/admin123)"

# Docker - Parar containers
docker-down:
	@echo "🛑 Parando containers..."
	$(DOCKER_COMPOSE) down
	@echo "✅ Containers parados!"

# Docker - Mostrar logs
docker-logs:
	@echo "📋 Mostrando logs dos containers..."
	$(DOCKER_COMPOSE) logs -f

# Docker - Reiniciar containers
docker-restart:
	@echo "🔄 Reiniciando containers..."
	$(DOCKER_COMPOSE) restart
	@echo "✅ Containers reiniciados!"

# Docker - Status dos containers
docker-status:
	@echo "📊 Status dos containers:"
	$(DOCKER_COMPOSE) ps

# Limpar arquivos temporários
clean:
	@echo "🧹 Limpando arquivos temporários..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "✅ Limpeza concluída!"

# Configurar pasta de datasets com exemplo
setup-datasets:
	@echo "📁 Criando pasta datasets..."
	mkdir -p datasets
	@echo "📝 Criando dataset de exemplo..."
	$(PYTHON) -c "import pandas as pd; import numpy as np; \
		dates = pd.date_range('2022-01-01', '2025-06-30', freq='D'); \
		n = len(dates); \
		df = pd.DataFrame({ \
			'data': dates, \
			'valor': np.random.uniform(50000, 150000, n), \
			'temp_max': np.random.uniform(20, 40, n), \
			'temp_min': np.random.uniform(10, 25, n), \
			'temp_media': np.random.uniform(15, 32, n), \
			'umid_max': np.random.uniform(70, 100, n), \
			'umid_min': np.random.uniform(30, 60, n), \
			'umid_mediana': np.random.uniform(50, 80, n), \
			'rad_max': np.random.uniform(15, 35, n), \
			'rad_min': np.random.uniform(0, 10, n), \
			'rad_mediana': np.random.uniform(8, 25, n), \
			'vento_raj_max': np.random.exponential(15, n), \
			'vento_vel_media': np.random.exponential(8, n), \
			'precipitacao_total': np.random.exponential(5, n) * (np.random.random(n) > 0.6), \
			'dia_semana': dates.day_name(), \
			'feriado': np.random.choice([0, 1], n, p=[0.95, 0.05]), \
			'tipo': '' \
		}); \
		df.to_csv('datasets/exemplo.csv', index=False); \
		print('✅ Dataset de exemplo criado: datasets/exemplo.csv')"

# Desenvolvimento completo
dev: install setup-datasets run-dev

# Produção completa
prod: docker-build docker-up

# Verificar saúde da API
health-check:
	@echo "🏥 Verificando saúde da API..."
	@curl -s http://localhost:$(API_PORT)/health | python -m json.tool || echo "❌ API não está respondendo"

# Executar API com monitoramento
monitor:
	@echo "📊 Iniciando API com monitoramento..."
	$(DOCKER_COMPOSE) up -d api prometheus grafana
	@echo "✅ Monitoramento iniciado!"
	@echo "📈 Grafana: http://localhost:3000 (admin/admin123)"
	@echo "📊 Prometheus: http://localhost:9090"

# Backup dos dados
backup:
	@echo "💾 Fazendo backup dos datasets..."
	mkdir -p backups
	tar -czf backups/datasets_$(shell date +%Y%m%d_%H%M%S).tar.gz datasets/
	@echo "✅ Backup criado em backups/"

# Atualizar dependências
update-deps:
	@echo "🔄 Atualizando dependências..."
	$(PIP) install --upgrade -r requirements.txt
	@echo "✅ Dependências atualizadas!"

.DEFAULT_GOAL := help