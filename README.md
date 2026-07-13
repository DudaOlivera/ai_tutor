# 🤖 Tutor IA — Agente WhatsApp de Inteligência Artificial

Chatbot educacional no WhatsApp que ensina conceitos de Inteligência Artificial de forma didática e conversacional. Utiliza LLMs (Groq/Gemini) com LangChain, processamento assíncrono com Redis/RQ, e integração com WhatsApp via Evolution API.

## Arquitetura

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌───────────┐
│  WhatsApp   │────▶│ Evolution API│────▶│  FastAPI    │────▶│  Redis    │
│  (usuário)  │◀────│  (webhook)   │     │  (webhook)  │     │  (fila)   │
└─────────────┘     └──────────────┘     └─────────────┘     └─────┬─────┘
                                                                     │
                    ┌──────────────┐     ┌─────────────┐     ┌─────▼─────┐
                    │   MongoDB    │◀────│  LangChain  │◀────│  Worker   │
                    │ (histórico)  │     │  + Groq LLM │     │   (RQ)    │
                    └──────────────┘     └─────────────┘     └───────────┘
```

## Stack

- **Backend**: Python 3.10+, FastAPI, Uvicorn
- **LLM**: Groq (Llama 3.3 70B) ou Google Gemini via LangChain
- **Fila**: Redis + RQ (processamento assíncrono)
- **Banco**: MongoDB (histórico de conversas e progresso)
- **WhatsApp**: Evolution API (conexão via QR Code)
- **Containerização**: Docker Compose

## Features

- Responde perguntas sobre IA de forma didática em português
- Classificador de domínio (só responde sobre IA, recusa outros temas)
- Guardrails contra uso malicioso (phishing, malware, etc.)
- Histórico de conversa por usuário com contexto para o LLM
- Progresso do aluno (tópicos aprendidos, nível)
- Processamento assíncrono (responde rápido ao webhook, processa em background)
- Filtro de números autorizados
- Suporte a múltiplos providers de LLM (Groq/Gemini)

## Como rodar

### Pré-requisitos

- Docker e Docker Compose
- Python 3.10+
- Conta no [Groq](https://console.groq.com/keys) (gratuito)

### Setup

```bash
# Clone o repositório
git clone https://github.com/DudaOlivera/ai_tutor.git
cd ai_tutor

# Crie o .env a partir do exemplo
cp .env.example .env
# Edite o .env com sua GROQ_API_KEY

# Suba os serviços (MongoDB, Redis, Evolution API)
docker compose up -d

# Instale dependências Python
pip install -r requirements.txt

# Rode a API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Conectar WhatsApp

1. Acesse `http://localhost:8080` (Evolution API)
2. Crie uma instância e escaneie o QR Code
3. Configure o webhook apontando para `http://seu-ip:8000/webhook/whatsapp`

### Testar sem WhatsApp

```bash
curl -X POST http://localhost:8000/test/message \
  -H "Content-Type: application/json" \
  -d '{"phone": "5511999999999", "text": "O que é RAG?", "sync": true}'
```

## Estrutura do projeto

```
├── app/
│   ├── main.py              # API FastAPI (webhook + endpoints)
│   ├── worker.py            # Worker RQ (processamento de mensagens)
│   ├── config.py            # Configurações via env vars
│   ├── database.py          # Conexão MongoDB
│   ├── queue.py             # Fila Redis/RQ
│   ├── chains/
│   │   └── tutor_chain.py   # Chain LangChain (prompt + LLM)
│   ├── prompts/
│   │   └── tutor_prompt.py  # System prompt do tutor
│   ├── services/
│   │   ├── classifier_service.py  # Classificador de domínio
│   │   ├── gemini_service.py      # Serviço LLM (Groq/Gemini)
│   │   ├── memory_service.py      # Histórico e progresso
│   │   └── whatsapp_service.py    # Envio via Evolution API
│   └── models/
│       └── schemas.py       # Schemas Pydantic
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Variáveis de ambiente

| Variável | Descrição |
|----------|-----------|
| `LLM_PROVIDER` | `groq` ou `gemini` |
| `GROQ_API_KEY` | Chave da API Groq |
| `MONGODB_URI` | URI do MongoDB |
| `REDIS_URL` | URL do Redis |
| `EVOLUTION_API_URL` | URL da Evolution API |
| `EVOLUTION_API_KEY` | Chave da Evolution API |
| `WHATSAPP_MOCK` | `true` para testes sem WhatsApp |
| `ALLOWED_NUMBERS` | Números autorizados (vírgula separados) |

## Licença

MIT
