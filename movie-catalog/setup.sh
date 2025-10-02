#!/bin/bash

# ==========================================
# Script de Configuração do Movie Catalog
# ==========================================

set -e  # Exit on any error

echo "🎬 Configurando Mini-plataforma Catálogo de Filmes..."
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
check_docker() {
    print_status "Verificando instalação do Docker..."
    if command -v docker &> /dev/null; then
        print_success "Docker encontrado: $(docker --version)"
    else
        print_error "Docker não encontrado. Instale o Docker primeiro."
        echo "Visite: https://docs.docker.com/get-docker/"
        exit 1
    fi

    if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
        print_success "Docker Compose encontrado"
    else
        print_error "Docker Compose não encontrado."
        exit 1
    fi
}

# Create project structure
create_structure() {
    print_status "Criando estrutura de diretórios..."
    
    # Create main directories
    mkdir -p api/src/routes
    mkdir -p api/src/utils
    mkdir -p frontend
    mkdir -p monitoring/grafana/provisioning/datasources
    mkdir -p monitoring/grafana/provisioning/dashboards
    mkdir -p monitoring/grafana/dashboards
    mkdir -p .github/workflows
    mkdir -p logs
    
    print_success "Estrutura de diretórios criada"
}

# Setup environment file
setup_env() {
    print_status "Configurando arquivo de ambiente..."
    
    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            cp .env.example .env
            print_success "Arquivo .env criado a partir do .env.example"
        else
            print_warning "Arquivo .env.example não encontrado. Criando .env básico..."
            cat > .env << EOF
# Database
POSTGRES_DB=movies_db
POSTGRES_USER=movies_user
POSTGRES_PASSWORD=$(openssl rand -base64 32)
DATABASE_URL=postgresql://movies_user:$(openssl rand -base64 32 | tr -d '=')@postgres:5432/movies_db

# API
API_PORT=3000
NODE_ENV=production

# Monitoring
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin123

# Docker Registry
DOCKER_REGISTRY=docker.io
DOCKER_USERNAME=your-username
EOF
            print_success "Arquivo .env básico criado"
        fi
    else
        print_warning "Arquivo .env já existe. Pulando..."
    fi
}

# Setup Grafana provisioning
setup_grafana() {
    print_status "Configurando Grafana..."
    
    # Datasource configuration
    cat > monitoring/grafana/provisioning/datasources/prometheus.yml << EOF
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
EOF

    # Dashboard provisioning
    cat > monitoring/grafana/provisioning/dashboards/dashboard.yml << EOF
apiVersion: 1

providers:
  - name: 'default'
    orgId: 1
    folder: ''
    type: file
    disableDeletion: false
    updateIntervalSeconds: 10
    allowUiUpdates: true
    options:
      path: /var/lib/grafana/dashboards
EOF

    # Simple dashboard for API metrics
    cat > monitoring/grafana/dashboards/api-dashboard.json << 'EOF'
{
  "dashboard": {
    "id": null,
    "title": "Movies Catalog API Metrics",
    "tags": ["movies", "api"],
    "timezone": "browser",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{route}}"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0}
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0}
      }
    ],
    "time": {"from": "now-1h", "to": "now"},
    "refresh": "5s"
  }
}
EOF

    print_success "Grafana configurado"
}

# Setup nginx configuration
setup_nginx() {
    print_status "Configurando Nginx..."
    
    cat > frontend/nginx.conf << EOF
worker_processes 1;

events {
    worker_connections 1024;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;
    
    log_format main '\$remote_addr - \$remote_user [\$time_local] "\$request" '
                    '\$status \$body_bytes_sent "\$http_referer" '
                    '"\$http_user_agent" "\$http_x_forwarded_for"';
    
    access_log /var/log/nginx/access.log main;
    error_log /var/log/nginx/error.log;
    
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/xml+rss application/json;
    
    server {
        listen 80;
        server_name localhost;
        root /usr/share/nginx/html;
        index index.html;
        
        # Security headers
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        
        # Cache static assets
        location ~* \.(css|js|png|jpg|jpeg|gif|ico|svg)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
        
        # API proxy
        location /api/ {
            proxy_pass http://api:3000/api/;
            proxy_set_header Host \$host;
            proxy_set_header X-Real-IP \$remote_addr;
            proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto \$scheme;
        }
        
        # Health endpoint proxy
        location /health {
            proxy_pass http://api:3000/health;
            proxy_set_header Host \$host;
            proxy_set_header X-Real-IP \$remote_addr;
        }
        
        # Metrics endpoint proxy
        location /metrics {
            proxy_pass http://api:3000/metrics;
            proxy_set_header Host \$host;
            proxy_set_header X-Real-IP \$remote_addr;
        }
        
        # Fallback to index.html for SPA
        location / {
            try_files \$uri \$uri/ /index.html;
        }
    }
}
EOF

    print_success "Nginx configurado"
}

# Create assets directory
setup_assets() {
    print_status "Configurando assets do frontend..."
    
    mkdir -p frontend/assets
    
    # Create a simple favicon.ico placeholder
    echo "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==" | base64 -d > frontend/assets/favicon.ico
    
    print_success "Assets do frontend configurados"
}

# Build and start containers
start_services() {
    print_status "Iniciando serviços Docker..."
    
    # Pull base images first
    docker-compose pull postgres grafana prometheus
    
    # Build and start services
    if docker-compose up -d --build; then
        print_success "Serviços iniciados com sucesso!"
        
        echo ""
        print_status "Aguardando inicialização dos serviços..."
        sleep 10
        
        # Wait for API to be healthy
        max_attempts=30
        attempt=1
        while [ $attempt -le $max_attempts ]; do
            if curl -s -f http://localhost:3000/health > /dev/null 2>&1; then
                print_success "API está funcionando!"
                break
            else
                print_status "Aguardando API... (tentativa $attempt/$max_attempts)"
                sleep 5
                ((attempt++))
            fi
        done
        
        if [ $attempt -gt $max_attempts ]; then
            print_warning "API pode não estar totalmente inicializada. Verifique os logs."
        fi
        
    else
        print_error "Falha ao iniciar serviços"
        exit 1
    fi
}

# Show final information
show_info() {
    print_success "Configuração concluída!"
    echo ""
    echo "🔗 URLs disponíveis:"
    echo "   Frontend:    http://localhost:8080"
    echo "   API:         http://localhost:3000"
    echo "   Health:      http://localhost:3000/health"
    echo "   Grafana:     http://localhost:3001 (admin/admin123)"
    echo "   Prometheus:  http://localhost:9090"
    echo ""
    echo "📋 Comandos úteis:"
    echo "   Ver logs:           docker-compose logs -f"
    echo "   Parar serviços:     docker-compose down"
    echo "   Reiniciar:          docker-compose restart"
    echo "   Rebuild:            docker-compose up -d --build"
    echo ""
    echo "📁 Estrutura criada:"
    tree -L 3 . 2>/dev/null || find . -type d -not -path '*/.*' | sed 's|[^/]*/|  |g'
}

# Main execution
main() {
    echo "Iniciando configuração..."
    
    check_docker
    create_structure
    setup_env
    setup_grafana
    setup_nginx
    setup_assets
    start_services
    show_info
    
    print_success "✅ Configuração completa! O Movie Catalog está rodando."
}

# Run main function
main "$@"