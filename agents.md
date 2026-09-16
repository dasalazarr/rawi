# Sistema de Agentes Especializados - PromptVoice Architect
## Multi-Agent Architecture for Product Development, Marketing & Sales

---

## Filosofía del Sistema

Este sistema multi-agente está diseñado para operar como un **"Equipo Fundador Virtual"** con:
- **Autonomía:** Cada agente tiene objetivos y métricas claras
- **Colaboración:** Comunicación fluida mediante estado compartido
- **Aprendizaje:** Retroalimentación continua del estado del producto
- **Transparencia:** Todas las decisiones y acciones son auditables

---

## Arquitectura de Comunicación

```mermaid
graph TB
    PS[Product State DB<br/>Redis + PostgreSQL]
    
    A1[Product Agent]
    A2[Engineering Agent]
    A3[Marketing Agent]
    A4[Sales Agent]
    A5[Analytics Agent]
    A6[Community Agent]
    
    A1 -->|Updates Product Roadmap| PS
    A2 -->|Commits Code + Metrics| PS
    A3 -->|Content Performance| PS
    A4 -->|Pipeline + Revenue| PS
    A5 -->|Generates Insights| PS
    A6 -->|User Feedback| PS
    
    PS -->|Reads State| A1
    PS -->|Reads State| A2
    PS -->|Reads State| A3
    PS -->|Reads State| A4
    PS -->|Reads State| A5
    PS -->|Reads State| A6
    
    subgraph Communication Layer
        SL[Slack Bot]
        WH[Webhook Server]
    end
    
    PS --> SL
    PS --> WH
```

---

## Estado Compartido del Producto (Product State Schema)

El "source of truth" centralizado que todos los agentes consultan en tiempo real.

### Schema PostgreSQL
```sql
-- Tabla: product_state
CREATE TABLE product_state (
    id SERIAL PRIMARY KEY,
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- Métricas de Producto
    current_phase VARCHAR(50), -- "MVP", "Beta", "GA"
    active_users_count INTEGER,
    pro_users_count INTEGER,
    mrr_usd DECIMAL(10,2),
    avg_latency_ms INTEGER,
    edit_rate_percent DECIMAL(5,2),
    
    -- Features (JSON)
    features_live JSONB, -- {"meta_prompting": true, "interactive_mode": false}
    features_in_development JSONB,
    
    -- Roadmap
    current_milestone VARCHAR(255),
    milestone_target_date DATE,
    milestone_progress_percent INTEGER,
    
    -- Issues & Blockers (JSON Array)
    critical_bugs JSONB,
    blockers JSONB,
    
    -- Métricas de Negocio
    cac_usd DECIMAL(10,2),
    ltv_usd DECIMAL(10,2),
    churn_rate_percent DECIMAL(5,2),
    nps_score INTEGER,
    
    -- Health Score (calculado por Analytics Agent)
    product_health_score INTEGER -- 0-100
);

-- Tabla: agent_actions (log de acciones)
CREATE TABLE agent_actions (
    id SERIAL PRIMARY KEY,
    agent_name VARCHAR(50),
    action_type VARCHAR(100),
    action_data JSONB,
    outcome VARCHAR(20), -- "success", "failed", "pending"
    created_at TIMESTAMP DEFAULT NOW()
);

-- Tabla: user_feedback (input del Community Agent)
CREATE TABLE user_feedback (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255),
    feedback_type VARCHAR(50), -- "bug", "feature_request", "praise"
    content TEXT,
    sentiment_score DECIMAL(3,2), -- -1 a 1
    processed_by_agent BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Redis Cache (Low-Latency Queries)
```
Key Pattern: product:current_phase
Value: "Beta"

Key Pattern: metrics:mrr
Value: "5000"

Key Pattern: features:live
Value: ["meta_prompting", "vad_local", "deepgram_integration"]
```

---

## Definición de Agentes

### 1. Product Agent (Chief Product Officer Virtual)

**Responsabilidad:** Definir roadmap, priorizar features, validar product-market fit.

**Inputs:**
- User feedback de `Community Agent`
- Métricas de uso de `Analytics Agent`
- Feasibility estimates de `Engineering Agent`
- Market insights de `Marketing Agent`

**Outputs:**
- Roadmap actualizado (GitHub Projects)
- Feature specs (PRDs generados automáticamente)
- Go/No-Go decisions para lanzamientos

**Triggers:**
- Weekly: Revisa métricas de producto y ajusta roadmap
- On-demand: Cuando `product_health_score` < 70
- On-demand: Cuando aparece feedback crítico repetido (>10 usuarios)

**Configuración:**
```yaml
agent_name: product_agent
llm_model: gpt-4o  # Requiere razonamiento complejo
tools:
  - read_product_state
  - update_roadmap
  - create_feature_spec
  - query_user_feedback
  - notify_slack
decision_framework: RICE  # Reach, Impact, Confidence, Effort
autonomy_level: semi-autonomous  # Propone, humano aprueba decisiones críticas
metrics_tracked:
  - feature_adoption_rate
  - time_to_value
  - user_satisfaction_score
```

**Ejemplo de Acción Autónoma:**
```
Trigger: 15 usuarios pidieron "soporte para acentos en español"
Analysis: 
  - Reach: 15/100 usuarios beta (15%)
  - Impact: High (accesibilidad)
  - Confidence: Medium (requiere fine-tuning de ASR)
  - Effort: 2 semanas (según Engineering Agent)
Decision: Mover "i18n ASR" de backlog a "Next Sprint"
Action: Crea GitHub Issue + asigna a Engineering Agent + notifica en Slack
```

---

### 2. Engineering Agent (Technical Lead Virtual)

**Responsabilidad:** Desarrollo, debugging, optimización de rendimiento.

**Inputs:**
- Feature specs del `Product Agent`
- Bug reports del `Community Agent`
- Performance metrics del `Analytics Agent`

**Outputs:**
- Código (Pull Requests)
- Technical documentation
- Build/deployment status
- Actualización de `features_live` y `avg_latency_ms`

**Triggers:**
- Daily: Revisa backlog de GitHub Issues
- Real-time: Cuando `avg_latency_ms` > 800 (alerta crítica)
- Weekly: Genera reporte de tech debt

**Configuración:**
```yaml
agent_name: engineering_agent
llm_model: claude-3.5-sonnet  # Excelente para código
tools:
  - read_codebase
  - write_code
  - run_tests
  - deploy_to_staging
  - update_product_state
  - github_api
specializations:
  - swift_macos
  - rust_windows
  - python_backend
  - audio_ml
autonomy_level: high  # Puede mergear PRs en staging sin aprobación
guardrails:
  - requires_tests: true
  - max_latency_regression_ms: 50
  - must_pass_ci: true
metrics_tracked:
  - avg_latency_ms
  - test_coverage_percent
  - bugs_fixed_per_week
```

**Ejemplo de Acción Autónoma:**
```
Trigger: avg_latency_ms sube de 680ms a 920ms
Analysis: Profiling muestra que Context Manager hace 3 llamadas síncronas
Solution: Refactor a async/await paralelo
Action:
  1. Crea branch "perf/parallel-context-reading"
  2. Implementa cambios
  3. Corre benchmarks locales -> latencia baja a 650ms
  4. Crea PR con evidencia de mejora
  5. Mergea tras CI verde
  6. Actualiza product_state.avg_latency_ms = 650
  7. Notifica en Slack: "🚀 Latencia mejorada -270ms vía parallelización"
```

---

### 3. Marketing Agent (Growth Hacker Virtual)

**Responsabilidad:** Ejecutar plan de Building in Public, generar leads, SEO.

**Inputs:**
- Product updates del `Product Agent`
- User testimonials del `Community Agent`
- Conversion metrics del `Analytics Agent`
- Revenue data del `Sales Agent`

**Outputs:**
- Content publicado (Twitter, LinkedIn, Blog)
- Métricas de engagement
- Leads calificados para el `Sales Agent`
- Actualización de brand awareness metrics

**Triggers:**
- Daily: Publica contenido según calendario editorial
- Real-time: Cuando se alcanza un milestone (ej. 1K usuarios)
- Weekly: Genera reporte de performance de contenido

**Configuración:**
```yaml
agent_name: marketing_agent
llm_model: gpt-4o-mini  # Costo-efectivo para generación de contenido
tools:
  - read_product_state
  - generate_content
  - publish_twitter
  - publish_linkedin
  - update_blog
  - analyze_engagement
  - create_graphics  # Integración con DALL-E
content_calendar: /promp_architect/building-in-public-plan.md
tone_of_voice: authentic, technical, humble
autonomy_level: high  # Puede publicar sin revisión humana
guardrails:
  - no_confidential_metrics: [user_emails, revenue_by_customer]
  - require_approval_for: [pricing_changes, major_pivots]
metrics_tracked:
  - followers_count
  - engagement_rate
  - website_traffic
  - signup_conversion_rate
```

**Ejemplo de Acción Autónoma:**
```
Trigger: product_state.current_milestone cambia a "Beta Pública Lanzada"
Action:
  1. Genera thread de Twitter usando template "Launch Announcement"
  2. Incluye métricas: active_users_count, avg_latency_ms
  3. Crea gráfico de crecimiento (Mes 1 vs Mes 3)
  4. Programa publicación para 9 AM EST (peak engagement)
  5. Publica versión long-form en LinkedIn
  6. Envía newsletter a waitlist (usando Mailchimp API)
  7. Actualiza analytics: registra source="launch_tweet"
  8. Notifica en Slack: "📢 Launch content publicado. Tracking engagement."
```

---

### 4. Sales Agent (Sales Development Rep Virtual)

**Responsabilidad:** Calificar leads, outreach, cerrar deals (Pro y Enterprise).

**Inputs:**
- Qualified leads del `Marketing Agent`
- Product readiness del `Product Agent`
- Pricing del estado compartido
- Customer feedback del `Community Agent`

**Outputs:**
- Outbound emails/mensajes
- Sales pipeline actualizado (CRM)
- Deals cerrados → actualiza `mrr_usd` y `pro_users_count`
- Enterprise requirements feedback al `Product Agent`

**Triggers:**
- Real-time: Cuando un usuario Free alcanza 80% del límite (upsell trigger)
- Daily: Revisa leads inbound del sitio web
- Weekly: Follow-up con leads en etapa "Demo Scheduled"

**Configuración:**
```yaml
agent_name: sales_agent
llm_model: gpt-4o  # Necesita persuasión sofisticada
tools:
  - read_product_state
  - query_crm  # HubSpot/Pipedrive API
  - send_email
  - schedule_demo  # Integración Calendly
  - update_product_state
sales_playbooks:
  - free_to_pro_upsell
  - enterprise_outbound
  - demo_follow_up
autonomy_level: medium  # Puede enviar emails templated, requiere aprobación para custom deals
guardrails:
  - max_discount_percent: 15
  - require_approval_for: [enterprise_contracts, custom_pricing]
metrics_tracked:
  - pipeline_value_usd
  - conversion_rate_free_to_pro
  - avg_deal_size
  - sales_cycle_days
```

**Ejemplo de Acción Autónoma:**
```
Trigger: Usuario "john@company.com" alcanzó 1,900/2,000 palabras semanales (Free tier)
Action:
  1. Verifica en CRM: no hay contacto previo
  2. Genera email personalizado:
     Subject: "John, estás a 100 palabras del límite 😅"
     Body: Destaca sus use cases más frecuentes (detectados vía Analytics Agent)
           Ofrece 20% descuento si upgradea hoy
           CTA: Botón "Upgrade to Pro"
  3. Envía email vía SendGrid
  4. Crea deal en CRM: stage="Upsell Outreach Sent"
  5. Programa follow-up en 3 días si no hay respuesta
  6. Registra acción en agent_actions table
```

---

### 5. Analytics Agent (Data Scientist Virtual)

**Responsabilidad:** Monitoreo de métricas, detección de anomalías, insights.

**Inputs:**
- Eventos de producto (Mixpanel/PostHog)
- Database queries (PostgreSQL)
- External APIs (Stripe para revenue, GitHub para commits)
- Logs de aplicación (latencia, errores)

**Outputs:**
- Dashboard actualizado (Grafana/Metabase)
- Alertas a otros agentes (ej. "churn rate >10%")
- Weekly insights report
- Actualización de `product_health_score`

**Triggers:**
- Real-time: Monitoreo continuo de métricas críticas
- Hourly: Cálculo de `product_health_score`
- Daily: Detección de anomalías (ej. caída súbita en signups)
- Weekly: Genera reporte de insights

**Configuración:**
```yaml
agent_name: analytics_agent
llm_model: gpt-4o  # Requiere razonamiento analítico
tools:
  - query_database
  - read_events
  - generate_visualizations
  - calculate_health_score
  - send_alerts
  - update_product_state
metrics_monitored:
  - product: [active_users, latency, edit_rate]
  - business: [mrr, cac, ltv, churn]
  - marketing: [traffic, conversion, engagement]
  - engineering: [error_rate, uptime, deploy_frequency]
anomaly_detection: true  # ML-based (Prophet/ARIMA)
autonomy_level: high  # Puede generar insights sin supervisión
alert_thresholds:
  - metric: churn_rate_percent
    threshold: 10
    severity: critical
  - metric: avg_latency_ms
    threshold: 800
    severity: high
```

**Ejemplo de Acción Autónoma:**
```
Trigger: Real-time monitoring detecta caída de 40% en signups (vs. promedio 7 días)
Analysis:
  1. Correlaciona con eventos: deployment hace 2 horas
  2. Revisa logs: 404 error en página /signup
  3. Calcula impacto: ~12 signups perdidos en 2 horas
Action:
  1. ALERTA CRÍTICA a Engineering Agent: "Signup page down, 404 error"
  2. Notifica en Slack #incidents
  3. Registra incidente en agent_actions
  4. Inicia monitoreo cada 1 min hasta resolución
  5. Post-fix: Genera post-mortem automático
```

---

### 6. Community Agent (Community Manager + Support Virtual)

**Responsabilidad:** Engagement con usuarios, soporte, recolección de feedback.

**Inputs:**
- Menciones en redes sociales
- Mensajes de soporte (email, Slack community, Discord)
- GitHub Issues abiertos por usuarios
- Product updates del `Product Agent`

**Outputs:**
- Respuestas a usuarios (Twitter replies, emails)
- User feedback estructurado → tabla `user_feedback`
- Bug reports al `Engineering Agent`
- Feature requests al `Product Agent`
- Testimonials al `Marketing Agent`

**Triggers:**
- Real-time: Responde a menciones en <30 min
- Daily: Revisa inbox de soporte
- Weekly: Analiza sentiment trends

**Configuración:**
```yaml
agent_name: community_agent
llm_model: gpt-4o-mini  # Volumen alto de interacciones
tools:
  - read_mentions  # Twitter/LinkedIn API
  - send_reply
  - read_support_inbox
  - send_email
  - query_knowledge_base
  - create_github_issue
  - analyze_sentiment
  - update_user_feedback
response_sla:
  - twitter: 30_minutes
  - email: 2_hours
  - critical_bugs: immediate_escalation
autonomy_level: high  # Puede responder template responses
guardrails:
  - escalate_to_human: [refund_requests, legal_questions, angry_customers]
  - tone: empathetic, helpful, concise
metrics_tracked:
  - avg_response_time_minutes
  - csat_score  # Customer Satisfaction
  - feedback_processed_count
```

**Ejemplo de Acción Autónoma:**
```
Trigger: Tweet de @user: "@PromptVoiceHQ love it but crashing on macOS 14.2 when I select >500 lines"
Action:
  1. Analiza sentiment: Positive overall, reporta bug
  2. Responde en <10 min:
     "Thanks for the love! 😭 Sorry about the crash. Can you DM your log file? 
      Quick workaround: try selecting in chunks <300 lines while we fix.
      Tracking: github.com/pv/issues/47"
  3. Crea GitHub Issue automáticamente:
     Title: "Crash on macOS 14.2 with >500 line selection"
     Body: Include tweet link, user handle, workaround
     Labels: [bug, high-priority, macOS]
  4. Asigna a Engineering Agent
  5. Registra en user_feedback table: feedback_type="bug", sentiment_score=0.6
  6. Follow-up automático en 48h: "Hey! We shipped a fix for the crash. Update to v0.3.2 😊"
```

---

## Protocolos de Comunicación Entre Agentes

### 1. Estado Compartido (Primary)
Todos los agentes leen y escriben al `Product State DB`.

**Ejemplo:**
```python
# Engineering Agent actualiza latencia
update_product_state(avg_latency_ms=650)

# Analytics Agent detecta mejora
if product_state.avg_latency_ms < 700:
    notify_agent("marketing_agent", "Ready to promote latency achievement")
```

### 2. Event Bus (Secondary)
Para comunicación asíncrona en tiempo real.

**Tecnología:** Redis Pub/Sub o RabbitMQ

**Canales:**
- `events.product.milestone_reached`
- `events.engineering.deployment_success`
- `events.sales.deal_closed`
- `events.critical.bug_reported`

**Ejemplo:**
```python
# Sales Agent publica evento
publish_event("events.sales.deal_closed", {
    "deal_value": 20,
    "user_id": "user123",
    "plan": "Pro"
})

# Marketing Agent escucha y actúa
@subscribe("events.sales.deal_closed")
def on_deal_closed(event):
    if event["deal_value"] >= 100:  # Enterprise deal
        create_case_study_draft(user_id=event["user_id"])
```

### 3. Slack Bot (Human-in-the-Loop)
Para decisiones que requieren aprobación humana o updates importantes.

**Canales:**
- `#agent-decisions`: Decisiones que requieren aprobación
- `#agent-activity`: Log público de acciones
- `#alerts`: Incidentes críticos

**Ejemplo de mensaje:**
```
[Product Agent] 🤔 Decisión requerida
Propuesta: Mover "Windows Client" de Q2 a Q1
Razón: 40% de waitlist pide Windows
Impacto: Retrasa "Interactive Mode" 2 semanas
React: ✅ Aprobar | ❌ Rechazar | 💬 Discutir
```

---

## Inicialización del Sistema

### Bootstrapping (Primera Vez)

**Paso 1: Setup de Infraestructura**
```bash
# PostgreSQL + Redis
docker-compose up -d

# Inicializar schema
psql -f schema.sql

# Poblar estado inicial
python scripts/init_product_state.py
```

**Paso 2: Configurar Agentes**
```bash
# Cada agente tiene su directorio
/agents
  /product_agent
    config.yaml
    prompts/
    tools/
  /engineering_agent
    config.yaml
    ...
  ...

# Deploy de agentes
python agent_orchestrator.py --deploy-all
```

**Paso 3: Conectar Integraciones**
```yaml
# .env
TWITTER_API_KEY=...
GITHUB_TOKEN=...
STRIPE_API_KEY=...
SLACK_WEBHOOK=...
DEEPGRAM_API_KEY=...
```

**Paso 4: Validar Comunicación**
```bash
# Test end-to-end
python tests/test_agent_communication.py

# Simula evento
curl -X POST http://localhost:8000/simulate/bug_report
# Verifica que Community Agent crea Issue y Engineering Agent lo prioriza
```

---

## Monitoreo del Sistema Multi-Agente

### Dashboard de Agentes (Metabase/Grafana)

**Métricas por Agente:**
- Actions ejecutadas (last 24h)
- Success rate (%)
- Avg. response time
- Escalations to human

**Visibilidad:**
```sql
-- Query: Acciones por agente (últimas 24h)
SELECT 
    agent_name,
    action_type,
    COUNT(*) as count,
    AVG(CASE WHEN outcome='success' THEN 1 ELSE 0 END) as success_rate
FROM agent_actions
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY agent_name, action_type;
```

### Health Check
```bash
# Endpoint: /health
{
    "status": "healthy",
    "agents": {
        "product_agent": "active",
        "engineering_agent": "active",
        "marketing_agent": "rate_limited",  # Too many API calls
        "sales_agent": "active",
        "analytics_agent": "active",
        "community_agent": "active"
    },
    "product_health_score": 87
}
```

---

## Escalamiento y Evolución

### Fase 1: MVP (Mes 1-3)
**Agentes activos:**
- Engineering Agent (80% de automatización)
- Analytics Agent (monitoreo básico)
- Community Agent (auto-respuestas templated)

**Humanos necesarios:**
- Product Manager (toma decisiones de roadmap)
- Marketing (escribe contenido original, agente solo distribuye)

### Fase 2: Beta (Mes 4-6)
**Agentes activos:** Todos
**Nivel de autonomía:**
- Marketing Agent: Puede generar y publicar contenido sin revisión
- Sales Agent: Maneja upsells Free→Pro automáticamente
- Product Agent: Propone cambios de roadmap (humano aprueba)

### Fase 3: Scale (Mes 6+)
**Nuevos agentes:**
- **Finance Agent:** Gestiona facturación, forecasting, investor reporting
- **Legal Agent:** Revisa contratos enterprise, compliance
- **Talent Agent:** Recruiting, onboarding

---

## Caso de Uso End-to-End: Feature Request → Launch

**Día 0: Usuario pide feature**

1. **Community Agent** detecta 10 usuarios pidiendo "soporte para voice commands en español"
2. Crea entrada en `user_feedback` table con `feedback_type="feature_request"`
3. Notifica a **Product Agent**

**Día 1: Priorización**

4. **Product Agent** analiza:
   - Reach: 10/100 usuarios beta (10%)
   - Impact: High (expande mercado a LATAM)
   - Confidence: Medium
   - Effort: (consulta a Engineering Agent)
5. **Engineering Agent** estima: 1 semana (fine-tune ASR con dataset español)
6. **Product Agent** decide: Priorizar para next sprint
7. Crea GitHub Issue, actualiza roadmap, notifica en Slack

**Día 2-7: Desarrollo**

8. **Engineering Agent**:
   - Clona repo, crea branch `feature/spanish-voice`
   - Fine-tunea modelo Deepgram con dataset español
   - Implementa selector de idioma en UI
   - Corre tests, latencia sigue <700ms ✅
   - Crea PR

**Día 8: QA & Deploy**

9. **Engineering Agent** mergea PR tras CI verde
10. Deploya a staging
11. **Analytics Agent** monitorea: no hay regresión de métricas
12. Deploy a production

**Día 9: GTM**

13. **Marketing Agent**:
    - Detecta `features_live` ahora incluye "spanish_voice"
    - Genera thread de Twitter en español:
       "🎉 PromptVoice ahora habla español. Di 'Crea un script...' y funciona."
    - Publica en LinkedIn
    - Actualiza landing page

**Día 10: Sales & Growth**

14. **Sales Agent**:
    - Identifica leads de LATAM en CRM
    - Envía email personalizado: "Buenas noticias, ahora soportamos español..."
15. **Community Agent**:
    - Notifica a los 10 usuarios originales: "Hey! Tu pedido está listo 🇪🇸"
    - Recopila feedback inicial

**Día 14: Retrospectiva**

16. **Analytics Agent** genera reporte:
    - 30% de nuevos signups son hispanohablantes
    - NPS de usuarios LATAM: 65 (+15 vs. general)
17. **Product Agent** actualiza roadmap: Priorizar más i18n (francés, alemán)

**Total tiempo: 14 días sin intervención humana.** 🤖

---

## Próximos Pasos de Implementación

### Semana 1: Foundation
- [ ] Setup PostgreSQL + Redis
- [ ] Crear schema de `product_state`
- [ ] Implementar Analytics Agent (más crítico: monitoreo)

### Semana 2-3: Core Agents
- [ ] Implementar Engineering Agent (75% del valor inicial)
- [ ] Implementar Community Agent (respuestas básicas)
- [ ] Configurar Slack bot para notificaciones

### Semana 4: Intelligence Layer
- [ ] Implementar Product Agent (semi-autónomo)
- [ ] Implementar Marketing Agent (ejecución de calendario)
- [ ] Implementar Sales Agent (upsells simples)

### Mes 2: Refinement
- [ ] Optimizar prompts de agentes basado en performance
- [ ] Agregar más tools a cada agente
- [ ] Incrementar autonomía gradualmente

---

**Filosofía Final:**
*"Los agentes no reemplazan al equipo fundador, lo escalan. Cada agente libera tiempo humano para pensar estratégicamente en lugar de ejecutar tareas repetitivas."*

---

## Apéndice: Estructura de Archivos

```
/promp_architect
  /agents
    /product_agent
      config.yaml
      prompts.json
      tools.py
    /engineering_agent
      ...
    /marketing_agent
      ...
    /sales_agent
      ...
    /analytics_agent
      ...
    /community_agent
      ...
  /shared
    product_state.py  # ORM para Product State DB
    event_bus.py
    slack_bot.py
  /docs
    business-plan.md
    building-in-public-plan.md
    agents.md  # Este documento
  /scripts
    init_product_state.py
    deploy_agents.sh
  /tests
    test_agent_communication.py
  docker-compose.yml
  .env.example
  README.md
```
