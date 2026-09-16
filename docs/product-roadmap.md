# Product Roadmap - PromptVoice Architect
## Features, Dependencies y Timeline

---

## Now → MVP (Mes 1-3)

### Core Features

#### ✅ Meta-Prompting Engine
**Status:** In Development  
**Owner:** Engineering Agent  
**Priority:** P0 (Blocker)

**Description:** Motor que transforma voz del usuario en prompts estructurados optimizados

**Technical Stack:**
- ASR: Deepgram Nova-2 (streaming)
- LLM: GPT-4o Mini
- VAD: Silero (local, <10ms)

**Success Metrics:**
- Latencia end-to-end <1s (baseline, luego <700ms)
- WER <5%
- Tasa de edición manual <15%

**Dependencies:** Ninguna (foundational)

---

#### ✅ Cliente macOS Nativo
**Status:** In Development  
**Owner:** Engineering Agent  
**Priority:** P0

**Features:**
- Interfaz flotante minimalista (SwiftUI)
- Captura de audio (AVFoundation)
- Push-to-talk (atajo teclado: ⌘+Shift+Space)
- Transcripción streaming en vivo

**Success Metrics:**
- Consumo RAM <200MB
- Latencia audio capture <50ms
- 20 usuarios alpha con NPS >40

**Dependencies:**
- Meta-Prompting Engine

---

#### ⏳ VAD Local (Silero)
**Status:** Planned  
**Owner:** Engineering Agent  
**Priority:** P0

**Description:** Detección de inicio/fin de voz para minimizar latencia y no enviar silencio a cloud

**Implementation:**
- Silero VAD model (2MB)
- 30ms frames, <1ms processing
- 300ms silence threshold → fin de frase

**Success Metrics:**
- False positive rate <5%
- Overhead <10ms total

**Dependencies:** Cliente macOS

---

### Infrastructure

#### ✅ Backend FastAPI
**Status:** In Development  
**Priority:** P1

**Features:**
- WebSocket para streaming de audio
- REST API para autenticación
- Proxy a Deepgram/OpenAI
- Rate limiting básico

**Tech:**
- Python 3.11+
- FastAPI + uvicorn
- PostgreSQL + Redis

**Dependencies:** Ninguna

---

#### ✅ Database Schema
**Status:** Planned  
**Priority:** P0

**Tables:**
- users (id, email, plan, words_used_week)
- prompts (id, user_id, transcription, meta_prompt, latency_ms, edited)
- product_state (agent coordination)

**Dependencies:** Backend FastAPI

---

## Next → Beta Pública (Mes 4-6)

### Contextualización Profunda

#### 🎯 Context Manager v1.0
**Status:** Planned  
**Owner:** Engineering Agent  
**Priority:** P0 (Differentiator)

**Description:** Lectura automática de texto seleccionado en IDE/navegador para inyectar contexto en prompts

**Technical Approach:**
- macOS: AXUIElement API (accesibilidad)
- Windows: UI Automation API (Rust)
- Detectar aplicación activa (VS Code, Chrome, Terminal)
- Extraer: texto seleccionado, línea actual, función contenedora

**Success Metrics:**
- 80% precisión en detección de contexto relevante
- 30% reducción en tiempo de creación de prompts vs dictado puro
- <100ms latency para leer contexto

**Dependencies:**
- Cliente macOS (Fase 1)
- Cliente Windows (ver abajo)

**Risks:**
- Cambios en Accessibility APIs de macOS/Windows
- Permisos de usuario (necesita explicar bien por qué)

**Mitigation:**
- Fallback a clipboard injection si API falla
- Onboarding claro sobre permisos de accesibilidad

---

#### 🔒 PII Scrubbing
**Status:** Planned  
**Owner:** Engineering Agent  
**Priority:** P0 (Enterprise Requirement)

**Description:** Detección client-side de datos sensibles antes de enviar contexto a cloud

**Implementation:**
```python
# Patterns to detect:
- API keys (AWS, OpenAI, GitHub tokens)
- Emails, phone numbers
- Credit cards
- Private IPs, SSNs
- Passwords (common patterns)
```

**UX:**
- Alert visual cuando se detecta PII
- Opción: "Redact & Continue" o "Cancel"
- Modo "Local-Only" (sin transmisión a cloud)

**Success Metrics:**
- 100% accuracy en test dataset (100 ejemplos)
- Zero leaks de PII en logs de producción
- Auditoría de seguridad externa aprobada

**Dependencies:** Context Manager

---

#### 🪟 Cliente Windows (Rust + Tauri)
**Status:** Planned  
**Owner:** Engineering Agent  
**Priority:** P1

**Description:** Paridad de features con macOS en Windows

**Tech Stack:**
- Rust (backend cliente)
- Tauri (UI con web tech)
- CPAL (audio capture)
- Windows UI Automation (context reading)

**Success Metrics:**
- Paridad 100% features con macOS
- Latencia <700ms p95
- 500 usuarios Windows en primer mes

**Dependencies:**
- MVP macOS completo (usar como referencia)

---

### Escalamiento

#### 📊 Analytics Integration (Mixpanel)
**Status:** Planned  
**Priority:** P1

**Events to Track:**
- voice_command_used
- prompt_generated (style, latency, edited)
- feature_adopted (context_manager, interactive_mode)
- conversion (free_to_pro)

**Privacy:**
- Anonimizar contenido de voz/prompts
- Solo metadata (timing, features usadas)

**Dependencies:** Backend

---

#### 🚀 Kubernetes Deployment
**Status:** Planned (Mes 6)  
**Priority:** P1

**Description:** Migrar de Docker Compose a K8s para escalar a 1000 usuarios

**Features:**
- Auto-scaling (2-10 pods según CPU)
- Load balancer
- Managed PostgreSQL (RDS) + Redis (ElastiCache)
- Multi-AZ deployment

**Dependencies:**
- Beta pública launch (tráfico suficiente)

---

## Later → Agente Conversacional (Mes 7-12)

### Modo Arquitecto Interactivo

#### 🤖 Diálogo Bidireccional + TTS
**Status:** Planned  
**Owner:** Product Agent + Engineering Agent  
**Priority:** P0 (Killer Feature)

**Description:** El agente puede hacer preguntas aclaratorias por voz antes de generar el prompt final

**UX Flow:**
```
User: "Analiza este código para bugs"
Agent (voz): "¿Quieres que incluya ejemplos de cómo arreglarlos, o solo los liste?
"
User: "Incluye ejemplos"
Agent: "Perfecto. ¿Prefieres enfoque zero-shot o few-shot?"
User: "Few-shot"
→ Genera meta-prompt refinado con esas specs
```

**Tech:**
- TTS: Azure Cognitive Services / ElevenLabs
- Memoria de sesión: Redis (último contexto, 5 turnos)
- LLM: GPT-4 con chain-of-thought para decidir cuándo preguntar

**Success Metrics:**
- 40% de sesiones usan modo interactivo
- Prompts generados con modo interactivo tienen <3% tasa de edición (vs 5% sin él)

**Dependencies:**
- Meta-prompting engine v1.0
- TTS integration

---

#### 🎨 Librería de Estilos (Style Transfer)
**Status:** Planned (Mes 10)  
**Priority:** P2

**Description:** 5 perfiles de voz predefinidos para generar prompts en diferentes tonos

**Estilos:**
1. **Analítico:** Estructurado, bullet points, métricas
2. **Creativo:** Narrativo, metafórico
3. **Socrático:** Preguntas que guían al LLM a razonar
4. **Didáctico:** Explicativo, paso a paso
5. **Técnico:** Jerga precisa, assumptions explícitas

**Implementation:**
- System prompts diferentes por estilo
- UI: Dropdown antes de hablar, o comando de voz "usa estilo creativo"
- Users pueden crear estilos custom (Mes 15: Marketplace)

**Success Metrics:**
- Usuarios crean 2.5 estilos personalizados en promedio
- 60% de usuarios prueban al menos 2 estilos

**Dependencies:** Meta-prompting v1.0

---

### Integraciones Profundas

#### 🛠️ Extensión VS Code
**Status:** Planned (Mes 9)  
**Priority:** P1

**Features:**
- Comandos de voz mapean a File System API
  - "Crea archivo utils.py" → `fs.createFile()`
  - "Renombra esta función a handleRequest" → Editor API
- Inyección de prompt directo en editor (no clipboard)
- Sidebar con historial de prompts

**Tech:**
- TypeScript (VS Code Extension API)
- WebSocket a backend para coordinar con agente

**Success Metrics:**
- 5K instalaciones en primer mes
- 60% de usuarios Pro usan la extensión

**Dependencies:**
- Meta-prompting v1.0
- Context Manager

---

#### 🛠️ Plugin JetBrains
**Status:** Planned (Mes 10)  
**Priority:** P2

**Description:** Paridad de features con VS Code para IntelliJ, PyCharm, WebStorm

**Tech:** Kotlin (IntelliJ Platform SDK)

**Dependencies:** Extensión VS Code (reutilizar lógica)

---

## Future → Enterprise & Plataforma (Mes 12-18)

### Enterprise Features

#### 🏢 Modo Local-Only (Whisper + Llama)
**Status:** Planned (Mes 12)  
**Priority:** P0 (Enterprise Deal Breaker)

**Description:** Transcripción y meta-prompting 100% on-premise, zero cloud

**Tech:**
- Whisper Large (o Medium según hardware cliente)
- Llama 3.2 13B (cuantizado 4-bit)
- Deployment: Docker Compose o Helm chart

**Performance:**
- Latency: 1-2s (acceptable en enterprise vs <700ms cloud)
- Hardware reqs: 16GB RAM, GPU opcional (acelera 5x)

**Success Metrics:**
- 3 clientes enterprise piloto (50+ seats)
- Zero incidentes de data leak

**Dependencies:**
- Whisper.cpp integration
- llama.cpp integration

---

#### 🔐 SSO + RBAC
**Status:** Planned (Mes 13)  
**Priority:** P1 (Enterprise)

**Features:**
- SAML 2.0, OAuth 2.0
- Roles: Admin, Developer, Viewer
- Audit logs de todas las acciones

**Dependencies:** Enterprise contracts firmados

---

#### 📜 SOC2 Type 1 Compliance
**Status:** Planned (Mes 15)  
**Priority:** P0 (Enterprise Sales)

**Scope:**
- Security policies documentadas
- Penetration testing
- Incident response plan
- Auditor externo

**Dependencies:** $80K budget, 3 meses de prep

---

### Plataforma

#### 🌐 API Pública
**Status:** Planned (Mes 15)  
**Priority:** P2

**Description:** Terceros pueden integrar PromptVoice en sus apps

**Features:**
- REST API (rate-limited)
- Webhooks para eventos
- SDK en Python, JS
- Documentación OpenAPI

**Success Metrics:**
- 50 integraciones de terceros
- 1M API calls/mes

**Dependencies:** Product-market fit consolidado

---

#### 🛒 Marketplace de Meta-Prompts
**Status:** Planned (Mes 16)  
**Priority:** P3

**Description:** Users comparten/venden plantillas de prompts

**Monetization:**
- PromptVoice toma 30% comisión
- Templates gratis + premium

**Dependencies:** Community activa (5K+ usuarios)

---

## Dependencies Graph

```mermaid
graph TD
    MVP[MVP macOS + Backend] --> CM[Context Manager]
    MVP --> WIN[Cliente Windows]
    CM --> PII[PII Scrubbing]
    WIN --> CM
    PII --> BETA[Beta Pública]
    
    BETA --> IM[Modo Interactivo]
    BETA --> VSC[VS Code Extension]
    IM --> STYLES[Librería Estilos]
    
    VSC --> JB[JetBrains Plugin]
    STYLES --> MARKET[Marketplace]
    
    BETA --> ENT[Enterprise Features]
    ENT --> SOC[SOC2 Compliance]
    ENT --> API[API Pública]
    
    style MVP fill:#90EE90
    style BETA fill:#FFD700
    style ENT fill:#87CEEB
```

---

## Backlog (Ideas Futuras)

- **Mobile App (iOS/Android):** Dictar prompts desde móvil, sincroniza con desktop
- **Integración Linear/Notion:** Crear tasks por voz
- **Multi-user Collaboration:** Equipos comparten librería de estilos
- **Voice Cloning:** TTS con voz del usuario (personalización extrema)
- **Offline Mode Full:** Todo funciona sin internet (Whisper + Llama siempre)

---

**Última Actualización:** 26 Nov 2025  
**Próxima Revisión:** Semanal (Product Agent)
