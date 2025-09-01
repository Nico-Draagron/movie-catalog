# Climate Business Analytics API

API RESTful para análise do impacto climático no desempenho do negócio, desenvolvida com FastAPI.

## 🌟 Características

- **FastAPI**: Framework moderno e rápido para APIs
- **Docker**: Containerização completa com Docker Compose
- **Nginx**: Proxy reverso com SSL/TLS
- **PostgreSQL**: Banco de dados para logs e metadados
- **Redis**: Cache e sessões
- **Prometheus + Grafana**: Monitoramento e métricas
- **Testes Automatizados**: Cobertura completa com pytest

## 📁 Estrutura do Projeto

```
climate-business-api/
├── main.py                 # API FastAPI principal
├── requirements.txt        # Dependências Python
├── Dockerfile             # Imagem Docker da API
├── docker-compose.yml     # Orquestração de serviços
├── nginx.conf            # Configuração do proxy reverso
├── Makefile              # Comandos de automação
├── test_api.py           # Script de testes
├── init.sql              # Inicialização do banco
├── prometheus.yml        # Configuração do Prometheus
├── datasets/             # Pasta para datasets CSV
│   └── exemplo.csv       # Dataset de exemplo
├── logs/                 # Logs da aplicação
└── backups/             # Backups dos datasets
```

## 🚀 Início Rápido

### Pré-requisitos

- Docker e Docker Compose
- Python 3.11+ (para desenvolvimento local)
- Make (opcional, para comandos automatizados)

### Instalação

1. **Clone o repositório:**
```bash
git clone <repository-url>
cd climate-business-api
```

2. **Usando Docker (Recomendado):**
```bash
# Construir e iniciar todos os serviços
make build
make up

# Ou usando docker-compose diretamente
docker-compose up -d
```

3. **Desenvolvimento Local:**
```bash
# Instalar dependências
make install

# Executar API em modo desenvolvimento
make dev
```

### Acesso

- **API**: http://localhost:8000
- **Documentação**: http://localhost:8000/docs
- **Grafana**: http://localhost:3000 (admin/admin123)
- **Prometheus**: http://localhost:9090

## 📡 Endpoints da API

### Principais Endpoints

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET    | `/` | Informações da API |
| GET    | `/health` | Health check |
| GET    | `/metrics` | Métricas gerais |
| GET    | `/datasets` | Listar datasets |
| GET    | `/datasets/{name}` | Obter dataset específico |
| POST   | `/datasets/{name}/analyze` | Analisar dataset |
| POST   | `/datasets/upload` | Upload de dataset |
| DELETE | `/datasets/{name}` | Remover dataset |
| GET    | `/export/{name}` | Exportar dataset |

### Exemplos de Uso

**1. Listar datasets disponíveis:**
```bash
curl http://localhost:8000/datasets
```

**2. Analisar um dataset:**
```bash
curl -X POST "http://localhost:8000/datasets/exemplo.csv/analyze"
```

**3. Upload de novo dataset:**
```bash
curl -X POST -F "file=@meu_dataset.csv" http://localhost:8000/datasets/upload
```

**4. Análise com filtro de data:**
```bash
curl -X POST "http://localhost:8000/datasets/exemplo.csv/analyze?start_date=2024-01-01&end_date=2024-01-31"
```

## 🔧 Comandos Make

```bash
# Desenvolvimento
make install    # Instalar dependências
make dev        # Executar em modo desenvolvimento
make test       # Executar testes

# Docker
make build      # Construir imagens
make up         # Iniciar serviços
make down       # Parar serviços
make logs       # Ver logs

# Utilitários
make backup     # Backup dos datasets
make restore    # Restaurar backup
make clean      # Limpar arquivos temporários
make health     # Verificar saúde da API
```

## 📊 Formato dos Dados

### Dataset CSV Esperado

```csv
data,temp_max,temp_min,temp_media,umid_max,umid_min,umid_mediana,rad_min,rad_max,rad_mediana,vento_raj_max,vento_vel_media,precipitacao_total,valor
2024-01-01,32.5,18.2,25.3,90.0,45.0,67.5,5.2,28.4,16.8,15.3,8.5,12.5,2500.75
```

### Colunas Obrigatórias

- `data`: Data no formato YYYY-MM-DD
- `temp_max`: Temperatura máxima (°C)
- `temp_min`: Temperatura mínima (°C)
- `temp_media`: Temperatura média (°C)
- `precipitacao_total`: Precipitação total (mm)
- `valor`: Valor do negócio (opcional para algumas análises)

## 🔍 Análises Disponíveis

### Impactos Climáticos

- **Chuva Forte**: Precipitação > 50mm
- **Calor Extremo**: Temperatura > 35°C
- **Vento Forte**: Rajadas > 40 km/h

### Correlações

- Correlação entre variáveis climáticas e valor do negócio
- Identificação das variáveis mais influentes

### Insights Automáticos

- Análise do impacto percentual de eventos extremos
- Identificação de padrões e tendências
- Recomendações baseadas nos dados

## 🧪 Testes

### Executar Testes

```bash
# Todos os testes
make test

# Testes específicos
python -m pytest test_api.py::TestAPI::test_health_check -v

# Testes no Docker
make test-docker
```

### Cobertura de Testes

- Endpoints da API
- Processamento de dados
- Cálculos de impacto climático
- Upload e validação de arquivos
- Tratamento de erros

## 📈 Monitoramento

### Métricas Disponíveis

- Número de requests por endpoint
- Tempo de resposta da API
- Taxa de erro
- Uso de recursos
- Estatísticas dos datasets

### Grafana Dashboards

- Performance da API
- Análise de datasets
- Alertas de sistema
- Métricas de negócio

## 🔒 Segurança

### Medidas Implementadas

- Rate limiting por IP
- Validação de entrada
- Sanitização de arquivos
- Headers de segurança
- Logs de auditoria

### Configuração SSL

Para produção, configure certificados SSL no Nginx:

```bash
# Gerar certificados (exemplo)
mkdir ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout ssl/key.pem -out ssl/cert.pem
```

## 🐳 Deploy em Produção

### Usando Docker

```bash
# Produção com SSL
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Variáveis de Ambiente

```bash
# .env
ENVIRONMENT=production
DATABASE_URL=postgresql://user:pass@postgres:5432/climate_db
REDIS_URL=redis://redis:6379/0
SECRET_KEY=your-secret-key
```

## 🛠️ Desenvolvimento

### Estrutura do Código

- `main.py`: Aplicação principal FastAPI
- `test_api.py`: Testes automatizados
- `Dockerfile`: Container da aplicação
- `requirements.txt`: Dependências Python

### Adicionando Novas Funcionalidades

1. Implementar endpoint em `main.py`
2. Adicionar testes em `test_api.py`
3. Atualizar documentação
4. Testar em ambiente local

## 🤝 Contribuição

1. Fork o projeto
2. Criar branch para feature (`git checkout -b feature/nova-funcionalidade`)
3. Commit das mudanças (`git commit -am 'Adicionar nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Criar Pull Request

## 📋 TODO

- [ ] Autenticação JWT
- [ ] Análises preditivas com ML
- [ ] WebSocket para updates em tempo real
- [ ] Cache inteligente com Redis
- [ ] Integração com APIs meteorológicas
- [ ] Exportação para diferentes formatos
- [ ] Dashboard web integrado

## 📞 Suporte

- **Documentação**: http://localhost:8000/docs
- **Issues**: GitHub Issues
- **Email**: support@climate-api.com

## 📄 Licença

Este projeto está licenciado sob a licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

---

**Climate Business Analytics API** - Transformando dados climáticos em insights de negócio 🌡️📊
