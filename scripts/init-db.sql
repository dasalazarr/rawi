-- Inicialización de base de datos para PromptVoice Architect

-- Habilitar extensión UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Tabla de Usuarios
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    plan VARCHAR(20) DEFAULT 'free', -- 'free', 'pro', 'enterprise'
    words_used_week INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Estado del Producto (Shared State para Agentes)
CREATE TABLE IF NOT EXISTS product_state (
    id SERIAL PRIMARY KEY,
    current_phase VARCHAR(50),
    active_users_count INTEGER DEFAULT 0,
    mrr_usd DECIMAL(10,2) DEFAULT 0.00,
    avg_latency_ms INTEGER DEFAULT 0,
    features_live JSONB DEFAULT '{}',
    product_health_score INTEGER DEFAULT 100,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Prompts (Historial)
CREATE TABLE IF NOT EXISTS prompts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    transcription TEXT,
    meta_prompt TEXT,
    style VARCHAR(50),
    latency_ms INTEGER,
    edited BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Acciones de Agentes (Audit Log)
CREATE TABLE IF NOT EXISTS agent_actions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_name VARCHAR(50) NOT NULL,
    action_type VARCHAR(100) NOT NULL,
    action_data JSONB,
    outcome VARCHAR(20), -- 'success', 'failed', 'pending'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Insertar estado inicial del producto
INSERT INTO product_state (current_phase, features_live)
VALUES ('MVP', '{"meta_prompting": true, "vad_local": true}')
ON CONFLICT DO NOTHING;
