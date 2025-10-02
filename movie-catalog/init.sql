-- ==========================================
-- Banco de dados para o Catálogo de Filmes
-- ==========================================

-- Criar extensões necessárias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Criar tabela de filmes (será criada automaticamente pelo Sequelize, mas mantemos como backup)
CREATE TABLE IF NOT EXISTS movies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(255) NOT NULL,
    director VARCHAR(255) NOT NULL,
    year INTEGER NOT NULL,
    genre VARCHAR(100) NOT NULL,
    rating DECIMAL(3,1),
    description TEXT,
    poster_url TEXT,
    duration INTEGER,
    country VARCHAR(100),
    language VARCHAR(50),
    budget BIGINT,
    box_office BIGINT,
    imdb_id VARCHAR(20) UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Constraints
    CONSTRAINT movies_year_check CHECK (year >= 1888 AND year <= 2030),
    CONSTRAINT movies_rating_check CHECK (rating >= 0.0 AND rating <= 10.0),
    CONSTRAINT movies_duration_check CHECK (duration > 0 AND duration <= 999),
    CONSTRAINT movies_budget_check CHECK (budget >= 0),
    CONSTRAINT movies_box_office_check CHECK (box_office >= 0),
    CONSTRAINT movies_imdb_id_format CHECK (imdb_id ~ '^tt[0-9]{7,8}$')
);

-- Criar índices para performance
CREATE INDEX IF NOT EXISTS idx_movies_title ON movies(title);
CREATE INDEX IF NOT EXISTS idx_movies_director ON movies(director);
CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(year);
CREATE INDEX IF NOT EXISTS idx_movies_genre ON movies(genre);
CREATE INDEX IF NOT EXISTS idx_movies_rating ON movies(rating);
CREATE INDEX IF NOT EXISTS idx_movies_created_at ON movies(created_at);

-- Índice composto para busca full-text
CREATE INDEX IF NOT EXISTS idx_movies_search ON movies 
    USING GIN (to_tsvector('portuguese', title || ' ' || director || ' ' || COALESCE(description, '')));

-- Trigger para atualizar updated_at automaticamente
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_movies_updated_at 
    BEFORE UPDATE ON movies 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ==========================================
-- Dados de exemplo (opcional para desenvolvimento)
-- ==========================================
INSERT INTO movies (title, director, year, genre, rating, description, duration, country, language) VALUES
('O Poderoso Chefão', 'Francis Ford Coppola', 1972, 'Crime', 9.2, 'A saga de uma família mafiosa americana durante os anos 40 e 50.', 175, 'Estados Unidos', 'Inglês'),
('Pulp Fiction', 'Quentin Tarantino', 1994, 'Crime', 8.9, 'Histórias interligadas de crime e redenção em Los Angeles.', 154, 'Estados Unidos', 'Inglês'),
('Cidade de Deus', 'Fernando Meirelles', 2002, 'Crime', 8.7, 'A história da Cidade de Deus, favela do Rio de Janeiro, contada através dos olhos de dois meninos.', 130, 'Brasil', 'Português'),
('Seven - Os Sete Crimes Capitais', 'David Fincher', 1995, 'Thriller', 8.6, 'Dois detetives caçam um serial killer que usa os sete pecados capitais como motivos.', 127, 'Estados Unidos', 'Inglês'),
('Central do Brasil', 'Walter Salles', 1998, 'Drama', 8.0, 'Uma professora aposentada ajuda um menino a encontrar o pai.', 110, 'Brasil', 'Português'),
('Parasita', 'Bong Joon-ho', 2019, 'Thriller', 8.5, 'Uma família pobre se infiltra na casa de uma família rica.', 132, 'Coreia do Sul', 'Coreano'),
('Matrix', 'Lana Wachowski', 1999, 'Ficção Científica', 8.7, 'Um programador descobre que a realidade é uma simulação.', 136, 'Estados Unidos', 'Inglês'),
('O Senhor dos Anéis: A Sociedade do Anel', 'Peter Jackson', 2001, 'Fantasia', 8.8, 'Um hobbit embarca em uma jornada para destruir um anel mágico.', 178, 'Nova Zelândia', 'Inglês')
ON CONFLICT (title, director, year) DO NOTHING;

-- ==========================================
-- Views úteis para relatórios
-- ==========================================

-- View de estatísticas por gênero
CREATE OR REPLACE VIEW genre_stats AS
SELECT 
    genre,
    COUNT(*) as total_movies,
    ROUND(AVG(rating), 1) as avg_rating,
    MIN(year) as earliest_year,
    MAX(year) as latest_year
FROM movies 
WHERE rating IS NOT NULL
GROUP BY genre
ORDER BY total_movies DESC;

-- View de filmes por década
CREATE OR REPLACE VIEW movies_by_decade AS
SELECT 
    (year / 10) * 10 as decade,
    COUNT(*) as total_movies,
    ROUND(AVG(rating), 1) as avg_rating,
    string_agg(DISTINCT genre, ', ' ORDER BY genre) as genres
FROM movies
GROUP BY decade
ORDER BY decade DESC;

-- View de top filmes
CREATE OR REPLACE VIEW top_movies AS
SELECT 
    title,
    director,
    year,
    genre,
    rating,
    description
FROM movies
WHERE rating IS NOT NULL
ORDER BY rating DESC, year DESC
LIMIT 20;

-- ==========================================
-- Função para busca full-text
-- ==========================================
CREATE OR REPLACE FUNCTION search_movies(search_term TEXT)
RETURNS TABLE (
    id UUID,
    title VARCHAR(255),
    director VARCHAR(255),
    year INTEGER,
    genre VARCHAR(100),
    rating DECIMAL(3,1),
    rank REAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        m.id,
        m.title,
        m.director,
        m.year,
        m.genre,
        m.rating,
        ts_rank(
            to_tsvector('portuguese', m.title || ' ' || m.director || ' ' || COALESCE(m.description, '')),
            plainto_tsquery('portuguese', search_term)
        ) as rank
    FROM movies m
    WHERE to_tsvector('portuguese', m.title || ' ' || m.director || ' ' || COALESCE(m.description, '')) 
          @@ plainto_tsquery('portuguese', search_term)
    ORDER BY rank DESC, m.rating DESC NULLS LAST;
END;
$$ LANGUAGE plpgsql;

-- ==========================================
-- Políticas de segurança (RLS) - opcional
-- ==========================================
-- ALTER TABLE movies ENABLE ROW LEVEL SECURITY;
-- CREATE POLICY movies_policy ON movies FOR ALL USING (true);

-- ==========================================
-- Comentários na tabela
-- ==========================================
COMMENT ON TABLE movies IS 'Tabela principal do catálogo de filmes';
COMMENT ON COLUMN movies.id IS 'Identificador único do filme (UUID)';
COMMENT ON COLUMN movies.title IS 'Título do filme';
COMMENT ON COLUMN movies.director IS 'Diretor principal do filme';
COMMENT ON COLUMN movies.year IS 'Ano de lançamento';
COMMENT ON COLUMN movies.genre IS 'Gênero principal do filme';
COMMENT ON COLUMN movies.rating IS 'Avaliação de 0.0 a 10.0';
COMMENT ON COLUMN movies.description IS 'Sinopse ou descrição do filme';
COMMENT ON COLUMN movies.poster_url IS 'URL da imagem do poster';
COMMENT ON COLUMN movies.duration IS 'Duração em minutos';
COMMENT ON COLUMN movies.country IS 'País de origem';
COMMENT ON COLUMN movies.language IS 'Idioma original';
COMMENT ON COLUMN movies.budget IS 'Orçamento de produção em dólares';
COMMENT ON COLUMN movies.box_office IS 'Bilheteria mundial em dólares';
COMMENT ON COLUMN movies.imdb_id IS 'ID do filme no IMDB (formato: tt1234567)';

-- Confirmar criação
SELECT 'Database initialized successfully!' as status;