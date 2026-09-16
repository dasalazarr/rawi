# Arquitectura Técnica - PromptVoice Architect
## Stack Tecnológico y Diseño del Sistema

---

## 1. Stack Tecnológico

### 1.1 Cliente Desktop

| Plataforma | Tecnología | Estado | Justificación |
|------------|------------|--------|---------------|
| **macOS** | Swift (SwiftUI) | ✅ **IMPLEMENTADO** | Acceso nativo a AVFoundation para audio. Bajo consumo RAM (<100MB). Optimización para chips Apple (M1/M2). |
| **Windows** | Rust + Tauri | 📋 Roadmap | Performance cercano al nativo, seguridad de memoria. UI web (HTML/JS) + backend Rust. Binarios pequeños vs Electron. |

**Implementación macOS (Swift/SwiftUI):**

**Componentes Principales:**
- `ContentView.swift`: UI principal con estado reactivo (@StateObject)
- `AudioRecorder.swift`: Gestión de grabación con AVAudioRecorder
  - Formato: WAV (Linear PCM, 44.1kHz, 16-bit)
  - Ubicación: App Sandbox Documents directory
- `NetworkService.swift`: Comunicación HTTP con backend
  - `uploadAudio()`: Multipart upload a `/process-audio`
  - `improvePrompt()`: JSON POST a `/improve-prompt`
  
**UI Features:**
- Indicador de conexión backend (health check)
- Animación de micrófono durante grabación (SF Symbols `waveform.circle.fill`)
- Área de texto scrollable para mostrar prompts
- Feedback de estado: "Transcribing..." → "Refining..." → Prompt final

**Pendiente (Roadmap):**
- VAD local (Silero VAD) - Actualmente detección manual (botón)
- Lectura de contexto del IDE vía AXUIElement API
- Interfaz flotante always-on-top

---

### 1.2 Backend Services

**Framework:** FastAPI (Python) con uvicorn/ASGI

**Razones:**
- Alto rendimiento asíncrono para streaming de audio
- Ecosistema ML rich (transformers, audio processing)
- Fácil integración con LLM APIs
- WebSocket support nativo para comunicación real-time

**Componentes:**
- API REST/WebSocket para cliente
- Gestión de usuarios y autenticación (JWT)
- Proxy para servicios externos (Deepgram, OpenAI)
- Analytics y métricas

---

### 1.3 Procesamiento de Voz

#### Speech-to-Text (ASR)

**Solución MVP:** Deepgram Nova-2 (API Cloud) ✅ **IMPLEMENTADO**
- **Modelo**: `nova-2` (estado del arte, Nov 2024)
- **WER**: <5% en inglés/español técnico
- **Latencia**: Real-time prerecorded (~1-2s para archivos de 10s)
- **Costo**: $0.0043 USD/min (~$1.30 por 5h/usuario/mes)
- **Configuración Actual**:
  - `detect_language=True`: Auto-detecta español/inglés
  - `smart_format=True`: Capitalización y puntuación automáticas
  - `punctuate=True`: Puntos, comas, signos de interrogación
- **Formato de Audio**: WAV, 44.1kHz, 16-bit PCM (capturado en macOS)
- **Endpoint Backend**: `POST /process-audio` (multipart/form-data)

**Solución Enterprise (Local):** OpenAI Whisper (on-premise)
- Modelo: Medium o Large según hardware
- Optimización: Faster-Whisper (~300ms por 30seg chunk)
- Privacy: 100% local, sin transmisión a cloud
- Deployment: whisper.cpp integrado en cliente

#### Voice Activity Detection (VAD)

**Modelo:** Silero VAD
- Precisión: >95% en ambientes ruidosos
- Latency: <1ms por frame (30ms frames)
- Footprint: 2MB model, ~5-10% CPU
- Language-independent

**Configuración:**
- Frame duration: 30ms
- Silence threshold: 300ms de silencio continuo → fin de frase
- Low latency mode: 10ms budget total

---

### 1.4 Modelos de Lenguaje (LLM)

#### Meta-Prompting Engine

**MVP:** GPT-4o Mini / GPT-3.5 Turbo (API)
- Latencia: <200ms target
- Costo: ~$0.08 por 1K prompts generados
- Capacidad: Razonamiento meta-prompting con Chain-of-Thought
- Context window: 8K tokens (suficiente para código + instrucción)

**Enterprise (Local):** Llama 3.2 / Mistral 7B
- Deployment: llama.cpp con cuantización 4-bit
- RAM: ~8GB para modelo 13B cuantizado
- Latency: 1-2s (aceptable en modo offline)
- Privacy: Sin transmisión de código a terceros

**Estrategia Multi-Modelo:**
- Cloud (default): Máxima calidad y velocidad
- Local (opt-in): Privacidad y compliance enterprise
- Fallback: Si cloud falla → modelo local automático

#### Implementación Actual: LangGraph Meta-Prompting Agent

**Arquitectura de Dos Pasos (Chain of Thought):**

```mermaid
graph LR
    A[Transcripción Raw] --> B[Analista de Intención]
    B --> C[Análisis Estructurado]
    C --> D[Arquitecto de Prompts]
    D --> E[Meta-Prompt Final]
    
    style B fill:#90EE90
    style D fill:#FFD700
```

**Node 1: Analista de Intención**
- **Objetivo**: Extraer explícitamente Objetivo, Caso de Uso, Alcance y Dominio
- **Prompt**: Deconstruye la transcripción en estrategia de prompting estructurada
- **Output**: JSON con campos clave (goal, use_case, constraints, domain)

**Node 2: Arquitecto de Prompts**
- **Objetivo**: Sintetizar análisis + transcripción en Mega-Prompt
- **Framework**: CO-STAR (Context, Objective, Style, Tone, Audience, Response)
- **Language Matching**: Output siempre en el mismo idioma que el input
- **Técnicas**: Chain of Thought, Variables placeholders ({{INPUT}}), Few-Shot cuando aplica

**Configuración Actual:**
- Modelo: `gpt-4-turbo-preview` (reasoning mejorado vs gpt-3.5)
- Temperature: 0.7 (balance creatividad/consistencia)
- Latencia Promedio: ~2-3s (2 llamadas secuenciales a OpenAI)

**Endpoints Backend:**
- `POST /process-audio`: Audio → Transcripción (Deepgram)
- `POST /improve-prompt`: Transcripción → Meta-Prompt (LangGraph)

---

## 2. Arquitectura del Sistema

### 2.1 Diagrama de Alto Nivel

```mermaid
graph TB
    subgraph "Cliente (macOS/Windows)"
        UI[UI Flotante<br/>SwiftUI/Tauri]
        MIC[Audio Capture<br/>AVFoundation/CPAL]
        VAD[Silero VAD<br/>Local]
        CTX[Context Manager<br/>AXUIElement/UIAutomation]
        CACHE[Local Cache<br/>SQLite]
    end
    
    subgraph "Backend Services"
        API[FastAPI Server<br/>WebSocket/REST]
        AUTH[Auth Service<br/>JWT]
        PROXY[STT Proxy]
        LLM[LLM Orchestrator]
    end
    
    subgraph "External APIs"
        DG[Deepgram Nova-2<br/>STT]
        GPT[OpenAI GPT-4o<br/>Meta-Prompting]
    end
    
    subgraph "Data Layer"
        PG[(PostgreSQL<br/>Users, Prompts, Metrics)]
        REDIS[(Redis<br/>Cache, Sessions)]
        S3[S3<br/>Audio Archive opcional]
    end
    
    MIC --> VAD
    VAD -->|Audio Stream| PROXY
    CTX --> LLM
    UI --> API
    API --> AUTH
    PROXY --> DG
    LLM --> GPT
    API --> PG
    API --> REDIS
    LLM --> CACHE
    
    style VAD fill:#90EE90
    style DG fill:#FFD700
    style GPT fill:#FFD700
    style PG fill:#87CEEB
    style REDIS fill:#FF6347
```

### 2.2 Flujo de Datos (Voice → Meta-Prompt)

**Latencia Budget Total: <700ms (p95)**

| Paso | Componente | Latencia Target | Acumulado |
|------|------------|-----------------|-----------|
| 1. VAD detecta fin de voz | Silero VAD (local) | <10ms | 10ms |
| 2. Audio stream → Deepgram | WebSocket | <50ms | 60ms |
| 3. Transcripción (streaming) | Deepgram Nova-2 | <300ms | 360ms |
| 4. Context reading (paralelo) | AXUIElement | <100ms | N/A (paralelo) |
| 5. Meta-prompt generation | GPT-4o Mini | <200ms | 560ms |
| 6. Render en UI | Cliente | <50ms | 610ms |
| **TOTAL** | | | **~610ms ✅** |

**Optimizaciones:**
- Context reading inicia cuando usuario empieza a hablar (paralelo a transcripción)
- Streaming de transcripción parcial permite empezar meta-prompting antes de frase completa
- Cache de meta-prompts comunes (Redis): latencia <50ms en cache hit

---

### 2.3 Arquitectura Multi-Agente

**Comunicación:** Event Bus (Redis Pub/Sub) + Estado Compartido (PostgreSQL)

```mermaid
graph LR
    subgraph "Agentes Especializados"
        A1[Voice Capture<br/>Agent]
        A2[ASR Agent<br/>Deepgram/Whisper]
        A3[Context Agent<br/>IDE Reader]
        A4[Meta-Prompt<br/>Generator]
        A5[TTS Agent<br/>opcional]
    end
    
    PS[(Product State<br/>PostgreSQL + Redis)]
    
    A1 -->|Audio| A2
    A2 -->|Text| A4
    A3 -->|Context| A4
    A4 -->|Prompt| UI[User Interface]
    A4 -->|Response opcional| A5
    A5 -->|Audio| UI
    
    A1 -.->|Update| PS
    A2 -.->|Update| PS
    A3 -.->|Update| PS
    A4 -.->|Update| PS
    PS -.->|Read| A1
    PS -.->|Read| A2
    PS -.->|Read| A3
    PS -.->|Read| A4
```

**Protocolos de Comunicación:**
1. **Locales (Cliente):** Delegados Swift / Channels Rust (in-memory, <1ms)
2. **Remotos (Backend):** Redis Pub/Sub o WebSocket events
3. **Estado Compartido:** PostgreSQL para persistencia, Redis para sesiones activas

---

## 3. Infraestructura

### 3.1 Base de Datos

**PostgreSQL (Principal)**
- Users, subscriptions (Free/Pro)
- Prompts history (metadata, no audio)
- Analytics events
- Agent actions log

**Redis (Cache + Sessions)**
- Session memory (diálogo conversacional)
- Cache de meta-prompts frecuentes
- Pub/Sub para eventos entre agentes
- Rate limiting

**Esquema Core:**
```sql
-- Usuarios
CREATE TABLE users (
    id UUID PRIMARY KEY,
    email VARCHAR(255) UNIQUE,
    plan VARCHAR(20), -- 'free' | 'pro' | 'enterprise'
    words_used_week INTEGER DEFAULT 0,
    created_at TIMESTAMP
);

-- Estado del Producto (para agentes)
CREATE TABLE product_state (
    id SERIAL PRIMARY KEY,
    current_phase VARCHAR(50),
    active_users INTEGER,
    mrr_usd DECIMAL(10,2),
    avg_latency_ms INTEGER,
    features_live JSONB,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Prompts generados
CREATE TABLE prompts (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    transcription TEXT,
    meta_prompt TEXT,
    style VARCHAR(50),
    latency_ms INTEGER,
    edited BOOLEAN, -- Si usuario editó manualmente
    created_at TIMESTAMP
);
```

---

### 3.2 Contenedores y Orquestación

**Desarrollo:** Docker Compose
```yaml
# docker-compose.yml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: promptvoice
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
  
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@postgres/promptvoice
      REDIS_URL: redis://redis:6379
      DEEPGRAM_API_KEY: ${DEEPGRAM_API_KEY}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
    depends_on:
      - postgres
      - redis

volumes:
  pgdata:
```

**Producción (Mes 6+):** Kubernetes (AWS EKS / GCP GKE)
- Auto-scaling de API pods (según carga)
- Managed PostgreSQL (RDS) y Redis (ElastiCache)
- Multi-region para baja latencia global

---

### 3.3 Servicios Cloud

**Provider:** AWS (agnóstico, portable a GCP/Azure)

| Servicio | AWS | Propósito |
|----------|-----|-----------|
| Cómputo | ECS Fargate / EKS | Contenedores backend |
| DB | RDS PostgreSQL | Base de datos principal |
| Cache | ElastiCache Redis | Sessions y cache |
| Storage | S3 | Audio archives (opcional), logs |
| CDN | CloudFront | Distribución de binarios cliente |
| Secrets | Secrets Manager | API keys (Deepgram, OpenAI) |
| Monitoring | CloudWatch + Sentry | Logs, métricas, errores |

**Regiones:**
- Primary: us-east-1 (MVP)
- Secondary: eu-west-1 (Mes 12, usuarios europeos)
- Latencia Target: <100ms API response desde cliente

---

## 4. Seguridad y Privacidad

### 4.1 Protección de Datos

**En Tránsito:**
- TLS 1.3 para toda comunicación cliente ↔ backend
- WebSocket Secure (WSS) para streaming de audio
- Certificate pinning en cliente (prevenir MITM)

**En Reposo:**
- PostgreSQL: Encryption at rest (AWS RDS default)
- S3: Server-side encryption (SSE-S3)
- API keys en Secrets Manager (rotación automática)

**PII Scrubbing (Client-side):**
```python
# Antes de enviar contexto a cloud
def scrub_sensitive_data(text: str) -> str:
    # Regex para detectar:
    # - API keys (AWS, OpenAI patterns)
    # - Emails
    # - Tarjetas de crédito
    # - IPs privadas
    # - Contraseñas (common patterns)
    
    text = re.sub(r'aws_access_key_id\s*=\s*\S+', '[REDACTED_KEY]', text)
    text = re.sub(r'sk-[a-zA-Z0-9]{48}', '[REDACTED_OPENAI_KEY]', text)
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
    # ... más patterns
    
    return text
```

**Modo Local-Only (Enterprise):**
- Whisper + Llama ejecutando on-premise
- Zero transmisión de audio/código a internet
- Deployment en VPC privada del cliente

---

### 4.2 Autenticación y Autorización

**MVP (Simple):**
- JWT tokens (short-lived: 1h, refresh: 7 días)
- Email + password (bcrypt hashed)
- Rate limiting: 1000 requests/hour por usuario

**Enterprise (Mes 12+):**
- SSO (SAML 2.0, OAuth 2.0)
- RBAC (roles: admin, developer, viewer)
- Audit logs de todas las acciones

---

## 5. Monitoreo y Observabilidad

### 5.1 Métricas Clave (APM)

**Producto:**
- Latencia p50, p95, p99 (target: p95 <700ms)
- WER (Word Error Rate) inferido de tasa de edición
- Prompts generados / usuario / día
- Adoption del modo interactivo (% de sesiones)

**Infraestructura:**
- CPU/RAM/Network por servicio (Docker stats)
- Error rate por endpoint (/transcribe, /generate-prompt)
- Database query performance (slow queries >100ms)
- External API latency (Deepgram, OpenAI)

**Negocio:**
- DAU, WAU, MAU
- MRR, churn rate
- Conversion Free → Pro
- CAC, LTV

**Herramientas:**
- Backend: Prometheus + Grafana
- Errors: Sentry (client + server)
- Analytics: Mixpanel (eventos de usuario)
- APM: Datadog o New Relic (opcional, Mes 6+)

---

### 5.2 Logging

**Estructura de Logs (JSON):**
```json
{
  "timestamp": "2025-11-26T23:00:00Z",
  "level": "INFO",
  "service": "meta-prompt-generator",
  "user_id": "uuid-xxx",
  "session_id": "session-yyy",
  "event": "prompt_generated",
  "latency_ms": 187,
  "model": "gpt-4o-mini",
  "style": "analytical",
  "edited": false
}
```

**Retención:**
- 7 días hot (Elasticsearch/CloudWatch)
- 90 días archive (S3 Glacier)
- PII: Anonimizar antes de log (nunca loggear audio crudo)

---

## 6. Performance Optimization

### 6.1 Estrategias de Latencia

**Paralelización:**
- Context reading inicia al detectar voz (no espera fin de transcripción)
- Transcripción streaming + meta-prompting incremental

**Caching (Redis):**
```python
# Cache de meta-prompts comunes
cache_key = f"prompt:{hash(transcription)}:{style}"
cached = redis.get(cache_key)
if cached:
    return cached  # <50ms
else:
    result = llm.generate(transcription, style)
    redis.setex(cache_key, 3600, result)  # TTL 1h
    return result
```

**Modelo Selection Runtime:**
- Peticiones simples → GPT-3.5 Turbo (más rápido)
- Peticiones complejas → GPT-4 (más capaz)
- Criterio: Longitud de contexto + keywords de complejidad

**Edge Computing (Futuro):**
- Replicar servicios en EU, APAC para usuarios globales
- CDN para inferencia en múltiples regiones

---

### 6.2 Escalabilidad

**Horizontal Scaling:**
- Backend API: Auto-scale pods en K8s (2-10 réplicas según CPU)
- Stateless design: cualquier pod puede servir cualquier request

**Database:**
- Read replicas para queries analíticos (no bloquear writes)
- Connection pooling (pgBouncer): max 100 conexiones

**Rate Limiting:**
- Free tier: 2000 palabras/semana → ~300 requests/week
- Pro tier: Ilimitado pero fair use (1000 req/hora soft limit)

---

## 7. Deployment Pipeline

### 7.1 CI/CD

**GitHub Actions Workflow:**
```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run tests
        run: |
          docker-compose up -d postgres redis
          pytest backend/tests --cov=80
  
  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Build Docker image
        run: docker build -t promptvoice-api:${{ github.sha }} .
      - name: Push to ECR
        run: |
          aws ecr get-login-password | docker login --username AWS --password-stdin
          docker push promptvoice-api:${{ github.sha }}
  
  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to ECS
        run: |
          aws ecs update-service --cluster prod --service api --force-new-deployment
```

**Stages:**
1. **Test:** Unit tests, integration tests (coverage >80%)
2. **Build:** Docker image, tag con commit SHA
3. **Deploy:** 
   - Staging (auto-deploy en push a `main`)
   - Production (manual approval en GitHub)

**Rollback:** Blue/Green deployment, rollback automático si health checks fallan

---

### 7.2 Ambientes

| Ambiente | Propósito | Deploy | Infraestructura |
|----------|-----------|--------|-----------------|
| **Local** | Desarrollo | Manual | Docker Compose |
| **Staging** | Testing pre-release | Auto (push a `main`) | AWS ECS Fargate (1 task) |
| **Production** | Usuarios reales | Manual approval | AWS EKS (multi-replica) |
| **Enterprise (on-prem)** | Clientes corporate | Manual (cliente deploy) | Docker Compose o K8s propio |

---

## 8. Roadmap Técnico

### Fase 1: MVP (Mes 1-3) ✅ COMPLETADO
- ✅ **Cliente macOS (Swift/SwiftUI)**: Funcional con grabación de audio WAV, UI con feedback visual
- ✅ **Deepgram Nova-2 Integration**: Transcripción con auto-detección de idioma (español/inglés)
- ✅ **Meta-Prompting Agent (LangGraph)**: Flujo Analista → Arquitecto con prompts en idioma original
- ✅ **Backend FastAPI**: Endpoints `/process-audio` y `/improve-prompt` operacionales
- ✅ **PostgreSQL + Redis**: Infraestructura dockerizada con `docker-compose`
- ✅ **End-to-End Flow**: Voz → Transcripción → Prompt mejorado funcionando
- **Latencia Real**: ~3-5s (Deepgram + GPT-4-turbo, target ajustado para analisis profundo)
- **Estado**: MVP técnico validado, listo para primeros usuarios alpha

### Fase 2: Beta (Mes 4-6)
- Context Manager (lectura IDE)
- PII Scrubbing
- Cliente Windows (Rust/Tauri)
- Kubernetes deployment
- Target: <700ms p95, 1000 usuarios

### Fase 3: Scale (Mes 7-12)
- Modo Arquitecto Interactivo (TTS bidireccional)
- Integraciones IDE (VS Code, JetBrains)
- Whisper + Llama local (enterprise)
- Multi-region deployment
- Target: 10K usuarios, <5% churn

### Fase 4: Enterprise (Mes 12-18)
- SSO, RBAC
- SOC2 Type 1 compliance
- On-premise deployment package
- API pública para terceros
- Target: 3+ enterprise clients, $1M ARR

---

## 9. Testing Strategy

### 9.1 Niveles de Testing

**Unit Tests (>80% coverage):**
- Lógica de negocio (meta-prompt generation)
- Data models (SQLAlchemy)
- Utilities (PII scrubbing regex)

**Integration Tests:**
- End-to-end: Audio → Transcripción → Prompt → UI
- External APIs (mocked): Deepgram, OpenAI
- Database operations

**Performance Tests:**
- Latency benchmarking: k6 load tests
- Target: p95 <700ms con 100 usuarios concurrentes
- Stress test: 1000 requests simultáneos

**Security Tests:**
- PII detection accuracy (test dataset con 100 ejemplos)
- Penetration testing (external, trimestral en production)

---

### 9.2 QA Checklist (Definition of Done)

Feature está "Done" cuando:
- [ ] Código implementado y revisado (PR aprobado)
- [ ] Tests unitarios passing (coverage >80%)
- [ ] Tests de integración passing
- [ ] Performance validado (<700ms latency)
- [ ] Security reviewed (no PII leaks)
- [ ] Documentación actualizada
- [ ] Deployed a staging y validado
- [ ] Product Owner aprueba

---

## Referencias Técnicas

**Tecnologías Core:**
- Swift: https://swift.org
- Rust + Tauri: https://tauri.app
- FastAPI: https://fastapi.tiangolo.com
- Deepgram: https://deepgram.com
- Silero VAD: https://github.com/snakers4/silero-vad
- Whisper: https://github.com/openai/whisper
- LLaMA: https://llama.meta.com

**Benchmarks:**
- Deepgram vs Whisper: https://modal.com/blog/whisper-vs-deepgram
- Voice AI Real-Time Guide: https://programmerraja.is-a.dev/post/2025/2025-Voice-AI-Guide

---

**Última Actualización:** 28 Nov 2025  
**Versión:** 2.0 - MVP Implementado (Deepgram + LangGraph + macOS Client funcional)
