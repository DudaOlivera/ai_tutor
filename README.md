# Tutor IA — Agente WhatsApp especializado em Inteligência Artificial

Chatbot educacional no WhatsApp que responde **apenas** dúvidas sobre IA, LLMs, RAG, agentes, embeddings, prompt engineering e temas relacionados. Fora desse domínio, o tutor recusa educadamente.

## Arquitetura

```
Usuário WhatsApp → Evolution API → Webhook FastAPI → Redis (fila) → Worker → LLM (Groq/Gemini) → Evolution API → Usuário
```

### Fluxo de uma mensagem

1. Usuário envia mensagem no WhatsApp
2. Evolution API dispara webhook `POST /webhook/whatsapp`
3. API enfileira job no Redis e responde rápido
4. Worker RQ processa:
   - Classifica se é sobre IA ou fora do domínio
   - Se IA → busca histórico no MongoDB, chama LLM, salva resposta
   - Envia resposta via Evolution API

## Stack

| Componente | Tecnologia |
|------------|------------|
| API | FastAPI |
| Fila | Redis + RQ |
| Banco | MongoDB |
| LLM | Groq (padrão) ou Gemini |
| WhatsApp | Evolution API v2 |
| Containers | Docker Compose |

## Estrutura

```
app/
├── main.py                 # Webhook + endpoints
├── config.py               # Variáveis de ambiente
├── database.py             # MongoDB
├── queue.py                # Fila Redis/RQ
├── worker.py               # Processamento assíncrono
├── chains/tutor_chain.py   # Chain LangChain
├── services/
│   ├── gemini_service.py   # Orquestra LLM + guardrails
│   ├── whatsapp_service.py # Envio via Evolution API
│   ├── classifier_service.py
│   └── memory_service.py
├── models/schemas.py
└── prompts/tutor_prompt.py
```

## Pré-requisitos

- Docker e Docker Compose
- Chave da Groq (gratuita): https://console.groq.com/keys
- Ou chave do Gemini: https://aistudio.google.com/apikey

## Configuração

```bash
cp .env.example .env
```

Edite `.env`:

```env
# LLM (escolha um)
LLM_PROVIDER=groq
GROQ_API_KEY=sua_chave_groq

# Evolution API (você define essa chave)
EVOLUTION_API_KEY=uma_senha_qualquer
EVOLUTION_INSTANCE=tutor-ia

# Pra testar sem WhatsApp real
WHATSAPP_MOCK=true
```

## Rodar com Docker

```bash
docker compose up -d
```

Isso sobe: MongoDB, Redis, PostgreSQL (Evolution), Evolution API, API FastAPI e Worker.

| Serviço | URL |
|---------|-----|
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| Evolution API | http://localhost:8080 |
| Evolution Manager | http://localhost:8080/manager |

## Conectar WhatsApp

1. Acesse http://localhost:8080/manager
2. Login com a `EVOLUTION_API_KEY` definida no `.env`
3. Crie instância com nome `tutor-ia`
4. Escaneie o QR code com WhatsApp
5. Configure o webhook da instância:

```bash
curl -X POST http://localhost:8080/webhook/set/tutor-ia \
  -H "Content-Type: application/json" \
  -H "apikey: SUA_EVOLUTION_API_KEY" \
  -d '{
    "webhook": {
      "url": "http://172.17.0.1:8000/webhook/whatsapp",
      "enabled": true,
      "webhookByEvents": true,
      "events": ["MESSAGES_UPSERT"]
    }
  }'
```

> No Linux, use `ip addr show docker0` pra confirmar o IP `172.17.0.1`.

6. No `.env`, mude `WHATSAPP_MOCK=false` e reinicie.

## Rodar localmente (sem Docker da API)

```bash
# Sobe só infra
docker compose up -d mongo redis postgres_evolution evolution

# Terminal 1 — API
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Worker
rq worker tutor_ia_messages --url redis://localhost:6379/0
```

## Testar

### Sem WhatsApp (sync)

```bash
curl -X POST http://localhost:8000/test/message \
  -H "Content-Type: application/json" \
  -d '{"phone": "5511999999999", "text": "O que é RAG?", "sync": true}'
```

### Health check

```bash
curl http://localhost:8000/health
```

### Envio direto pela Evolution

```bash
curl -X POST http://localhost:8080/message/sendText/tutor-ia \
  -H "Content-Type: application/json" \
  -H "apikey: SUA_EVOLUTION_API_KEY" \
  -d '{"number": "5511999999999", "text": "Teste"}'
```

## Variáveis de ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `LLM_PROVIDER` | `groq` ou `gemini` | `groq` |
| `GROQ_API_KEY` | Chave Groq | — |
| `GROQ_MODEL` | Modelo Groq | `llama-3.3-70b-versatile` |
| `GEMINI_API_KEY` | Chave Gemini (se usar) | — |
| `GEMINI_MODEL` | Modelo Gemini | `gemini-2.0-flash` |
| `MONGODB_URI` | URI MongoDB | `mongodb://localhost:27017` |
| `REDIS_URL` | URI Redis | `redis://localhost:6379/0` |
| `EVOLUTION_API_URL` | URL da Evolution API | `http://localhost:8080` |
| `EVOLUTION_API_KEY` | Chave de autenticação | — |
| `EVOLUTION_INSTANCE` | Nome da instância | `tutor-ia` |
| `WHATSAPP_MOCK` | Modo mock (não envia) | `false` |
| `HISTORY_LIMIT` | Msgs de histórico pro LLM | `10` |
| `MAX_RESPONSE_CHARS` | Limite de caracteres | `2000` |

## Guardrails

- Classificador por palavras-chave (só temas de IA)
- Bloqueio de pedidos maliciosos
- Prompt de sistema com recusa fora de escopo
- Limite de tamanho da resposta
- Pós-processamento na saída do LLM

## Licença

Projeto educacional — use e adapte livremente.
# ai_tutor
