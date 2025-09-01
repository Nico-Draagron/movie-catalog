-- Climate Business Analytics Database
-- Inicialização do banco de dados PostgreSQL

-- Criar extensões necessárias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Tabela para logs da API
CREATE TABLE IF NOT EXISTS api_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    method VARCHAR(10) NOT NULL,
    endpoint TEXT NOT NULL,
    status_code INTEGER NOT NULL,
    response_time_ms INTEGER,
    user_agent TEXT,
    ip_address INET,
    request_body JSONB,
    response_body JSONB,
    error_message TEXT
);

-- Tabela para metadados de datasets
CREATE TABLE IF NOT EXISTS datasets_metadata (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    filename VARCHAR(255) NOT NULL UNIQUE,
    original_name VARCHAR(255) NOT NULL,
    file_size BIGINT NOT NULL,
    upload_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    records_count INTEGER,
    columns_info JSONB,
    data_range_start DATE,
    data_range_end DATE,
    checksum VARCHAR(64),
    status VARCHAR(20) DEFAULT 'active',
    created_by VARCHAR(100),
    tags TEXT[]
);

-- Tabela para análises realizadas
CREATE TABLE IF NOT EXISTS analysis_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    dataset_id UUID REFERENCES datasets_metadata(id),
    analysis_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    analysis_type VARCHAR(50) NOT NULL,
    parameters JSONB,
    results JSONB,
    execution_time_ms INTEGER,
    status VARCHAR(20) DEFAULT 'completed'
);

-- Tabela para alertas e notificações
CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    dataset_id UUID REFERENCES datasets_metadata(id),
    threshold_value DECIMAL,
    actual_value DECIMAL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20) DEFAULT 'active'
);

-- Tabela para configurações do sistema
CREATE TABLE IF NOT EXISTS system_config (
    key VARCHAR(100) PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_by VARCHAR(100)
);

-- Índices para performance
CREATE INDEX IF NOT EXISTS idx_api_logs_timestamp ON api_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_api_logs_endpoint ON api_logs(endpoint);
CREATE INDEX IF NOT EXISTS idx_api_logs_status ON api_logs(status_code);

CREATE INDEX IF NOT EXISTS idx_datasets_filename ON datasets_metadata(filename);
CREATE INDEX IF NOT EXISTS idx_datasets_status ON datasets_metadata(status);
CREATE INDEX IF NOT EXISTS idx_datasets_upload ON datasets_metadata(upload_timestamp);

CREATE INDEX IF NOT EXISTS idx_analysis_dataset ON analysis_history(dataset_id);
CREATE INDEX IF NOT EXISTS idx_analysis_timestamp ON analysis_history(analysis_timestamp);
CREATE INDEX IF NOT EXISTS idx_analysis_type ON analysis_history(analysis_type);

CREATE INDEX IF NOT EXISTS idx_alerts_type ON alerts(alert_type);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);
CREATE INDEX IF NOT EXISTS idx_alerts_created ON alerts(created_at);

-- Inserir configurações padrão
INSERT INTO system_config (key, value, description) VALUES
('api_version', '"1.0.0"', 'Versão da API'),
('max_file_size_mb', '100', 'Tamanho máximo de arquivo em MB'),
('retention_days', '365', 'Dias de retenção de logs'),
('alert_thresholds', '{"temperature_extreme": 35, "rain_heavy": 50, "wind_strong": 40}', 'Limites para alertas climáticos'),
('analysis_cache_hours', '24', 'Horas de cache para análises')
ON CONFLICT (key) DO NOTHING;

-- Função para limpeza automática de logs antigos
CREATE OR REPLACE FUNCTION cleanup_old_logs()
RETURNS void AS $$
BEGIN
    DELETE FROM api_logs 
    WHERE timestamp < NOW() - INTERVAL '365 days';
    
    DELETE FROM analysis_history 
    WHERE analysis_timestamp < NOW() - INTERVAL '365 days';
END;
$$ LANGUAGE plpgsql;

-- Criar usuário para a aplicação (se não existir)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'climate_app') THEN
        CREATE ROLE climate_app WITH LOGIN PASSWORD 'climate_app_pass';
    END IF;
END
$$;

-- Conceder permissões
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO climate_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO climate_app;

-- Views úteis
CREATE OR REPLACE VIEW v_dataset_summary AS
SELECT 
    d.filename,
    d.original_name,
    d.records_count,
    d.data_range_start,
    d.data_range_end,
    d.upload_timestamp,
    d.status,
    COUNT(a.id) as analysis_count,
    MAX(a.analysis_timestamp) as last_analysis
FROM datasets_metadata d
LEFT JOIN analysis_history a ON d.id = a.dataset_id
WHERE d.status = 'active'
GROUP BY d.id, d.filename, d.original_name, d.records_count, 
         d.data_range_start, d.data_range_end, d.upload_timestamp, d.status;

CREATE OR REPLACE VIEW v_api_stats AS
SELECT 
    DATE(timestamp) as date,
    COUNT(*) as total_requests,
    COUNT(*) FILTER (WHERE status_code >= 200 AND status_code < 300) as success_requests,
    COUNT(*) FILTER (WHERE status_code >= 400) as error_requests,
    AVG(response_time_ms) as avg_response_time,
    MAX(response_time_ms) as max_response_time
FROM api_logs
WHERE timestamp >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(timestamp)
ORDER BY date DESC;

-- Comentários nas tabelas
COMMENT ON TABLE api_logs IS 'Logs de requisições da API';
COMMENT ON TABLE datasets_metadata IS 'Metadados dos datasets carregados';
COMMENT ON TABLE analysis_history IS 'Histórico de análises realizadas';
COMMENT ON TABLE alerts IS 'Alertas e notificações do sistema';
COMMENT ON TABLE system_config IS 'Configurações do sistema';

COMMENT ON VIEW v_dataset_summary IS 'Resumo dos datasets com estatísticas';
COMMENT ON VIEW v_api_stats IS 'Estatísticas da API por dia';

-- Log da inicialização
INSERT INTO api_logs (method, endpoint, status_code, response_time_ms, request_body) 
VALUES ('SYSTEM', '/database/init', 200, 0, '{"message": "Database initialized successfully"}');
