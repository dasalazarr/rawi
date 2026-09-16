# Changelog - PromptVoice Architect

Todos los cambios notables del proyecto están documentados aquí.

El formato está basado en [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [MVP 1.0] - 2025-11-28

### 🎉 Hito: Primer MVP Funcional End-to-End

**Estado**: Voice → Transcription → Improved Prompt funcionando completamente.

### Agregado

#### Backend (FastAPI)
- ✅ Endpoint `POST /process-audio`: Recibe audio WAV y devuelve transcripción vía Deepgram Nova-2
- ✅ Endpoint `POST /improve-prompt`: Transforma transcripción en meta-prompt usando LangGraph
- ✅ Integración Deepgram con auto-detección de idioma (`detect_language=True`)
- ✅ Agente de Meta-Prompting con arquitectura de dos pasos:
  - **Analista de Intención**: Extrae objetivo, scope, dominio
  - **Arquitecto de Prompts**: Genera Mega-Prompt usando framework CO-STAR
- ✅ Language Matching: Prompts generados en el mismo idioma que la entrada (español/inglés)
- ✅ Infraestructura Docker: PostgreSQL + Redis + FastAPI vía `docker-compose.yml`

#### Cliente macOS (Swift/SwiftUI)
- ✅ App nativa macOS con UI minimalista
- ✅ Grabación de audio en formato WAV (AVFoundation, 44.1kHz, 16-bit PCM)
- ✅ Upload de audio al backend (`NetworkService.uploadAudio()`)
- ✅ Integración con endpoint `/improve-prompt` para meta-prompting
- ✅ UI reactiva con estados: Recording → Transcribing → Refining → Final Prompt
- ✅ Indicador de salud del backend (conexión verde/roja)
- ✅ Animaciones visuales durante grabación (SF Symbols)

#### Documentación
- ✅ `docs/technical-architecture.md`: Actualizado con implementación real
- ✅ `CHANGELOG.md`: Creado para tracking de cambios

### Cambiado
- 🔧 Deepgram: De `language="es"` fijo a `detect_language=True` para soporte multiidioma
- 🔧 Agente: De prompt único a flujo de 2 pasos (Análisis → Arquitectura)
- 🔧 macOS Client: De mock response a integración real con backend

### Arreglado
- 🐛 Transcripción vacía en inglés (por `language="es"` hardcoded)
- 🐛 Prompts generados en inglés cuando input era español
- 🐛 Agente ejecutando tarea en vez de generar meta-prompt

### Performance
- ⏱️ Latencia end-to-end actual: ~3-5s (aceptable para MVP con análisis profundo)
  - Deepgram transcription: ~1-2s
  - LangGraph (2x OpenAI calls): ~2-3s
- 🎯 Target optimizado (futuro): <700ms para casos simples, streaming de transcripción parcial

---

## Siguientes Pasos (Roadmap)

### Fase 1.1 - Optimizations (Mes 1-2)
- [ ] Implementar VAD local (Silero) en cliente macOS
- [ ] Streaming de transcripción para empezar meta-prompting antes
- [ ] Cache de prompts comunes en Redis
- [ ] Reducir latencia a <2s para casos simples

### Fase 2 - Context Awareness (Mes 2-3)
- [ ] Lectura de contexto del IDE vía AXUIElement API (macOS)
- [ ] PII Scrubbing client-side antes de enviar a cloud
- [ ] Modo flotante always-on-top

### Fase 3 - Cross-Platform (Mes 3-6)
- [ ] Cliente Windows (Rust + Tauri)
- [ ] Plugin VS Code (alternativa a app nativa)
- [ ] Modo interactivo bidireccional (TTS de respuesta)

---

## Stack Tecnológico Actual

### Backend
- **Framework**: FastAPI (Python 3.11)
- **Transcripción**: Deepgram Nova-2 API
- **LLM**: OpenAI GPT-4-turbo-preview
- **Orchestration**: LangGraph (para multi-step agent)
- **Database**: PostgreSQL 15 + Redis 7
- **Deployment**: Docker Compose

### Cliente
- **macOS**: Swift 5, SwiftUI, AVFoundation
- **Windows**: (Pendiente) Rust + Tauri

### Dependencias Clave
```
backend/requirements.txt:
- fastapi==0.109.0
- deepgram-sdk==3.2.0
- langgraph
- langchain-openai
- sqlalchemy==2.0.23
- redis==5.0.1
```

---

**Contacto**: @dasalazarr  
**Repo**: (Private Beta)  
**Licencia**: Proprietary (Early Development)
