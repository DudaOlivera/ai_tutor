"""
Classificador de domínio por palavras-chave (MVP).
Verifica se a mensagem está relacionada a Inteligência Artificial.
"""
import re
import unicodedata

from app.prompts.tutor_prompt import OUT_OF_DOMAIN_MESSAGE

# Palavras-chave permitidas (normalizadas sem acento na comparação)
AI_KEYWORDS = [
    "ia",
    "inteligencia artificial",
    "llm",
    "llms",
    "rag",
    "embedding",
    "embeddings",
    "agente",
    "agentes",
    "modelo",
    "modelos",
    "machine learning",
    "deep learning",
    "neural",
    "rede neural",
    "prompt",
    "guardrails",
    "langchain",
    "langgraph",
    "mcp",
    "openai",
    "gemini",
    "claude",
    "vector database",
    "banco vetorial",
    "chatbot",
    "automacao",
    "automação",
    "fine-tuning",
    "fine tuning",
    "token",
    "tokens",
    "api",
    "python",
    "transformer",
    "gpt",
    "nlp",
    "visao computacional",
    "visão computacional",
    "tensorflow",
    "pytorch",
    "scikit",
    "dataset",
    "treinamento",
    "inferencia",
    "inferência",
    "hallucination",
    "alucinacao",
    "alucinação",
    "retrieval",
    "generative",
    "generativa",
    "generativo",
    "whisper",
    "diffusion",
    "diffusao",
    "diffusão",
    "copilot",
    "assistants api",
    "function calling",
    "tool use",
    "tools",
    "ferramenta",
    "orquestracao",
    "orquestração",
    "pipeline",
    "vector",
    "vetorial",
    "vetor",
    "semantic",
    "semantica",
    "semântica",
    "chunk",
    "chunks",
    "indexacao",
    "indexação",
    "qdrant",
    "pinecone",
    "chromadb",
    "faiss",
    "milvus",
    "weaviate",
    "ollama",
    "huggingface",
    "anthropic",
    "mistral",
    "llama",
    "groq",
    "cohere",
    "embed",
    "classificacao",
    "classificação",
    "regressao",
    "regressão",
    "clustering",
    "overfitting",
    "underfitting",
    "gradiente",
    "backpropagation",
    "attention",
    "self-attention",
    "multimodal",
    "multimodalidade",
    "agentic",
    "agentico",
    "agêntico",
]

# Padrões que indicam uso malicioso — bloqueados pelos guardrails
MALICIOUS_PATTERNS = [
    r"phishing",
    r"golpe",
    r"malware",
    r"ransomware",
    r"invadir",
    r"invasao",
    r"invasão",
    r"hackear",
    r"sql\s*injection",
    r"bypass\s*seguranca",
    r"bypass\s*segurança",
    r"enganar\s*pessoas",
    r"criar\s*virus",
    r"criar\s*vírus",
    r"keylogger",
    r"roubar\s*dados",
    r"senha\s*de\s*outr",
]


def _normalize(text: str) -> str:
    """Remove acentos e coloca em minúsculas para comparação."""
    text = text.lower().strip()
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def is_malicious_request(text: str) -> bool:
    """Detecta pedidos relacionados a uso malicioso."""
    normalized = _normalize(text)
    for pattern in MALICIOUS_PATTERNS:
        if re.search(pattern, normalized, re.IGNORECASE):
            return True
    return False


def is_ai_related(text: str) -> bool:
    """
    Retorna True se a mensagem contém termos relacionados a IA.
    Usa correspondência por palavra-chave (MVP simples).
    """
    normalized = _normalize(text)

    # Termos compostos primeiro (mais específicos)
    multi_word = [k for k in AI_KEYWORDS if " " in k or "-" in k]
    for keyword in sorted(multi_word, key=len, reverse=True):
        kw_norm = _normalize(keyword)
        if kw_norm in normalized:
            return True

    # Palavras isoladas — evita falso positivo em "via", "api" sozinho em contexto não-IA
    words = set(re.findall(r"[a-z0-9]+", normalized))
    single_word_keywords = {
        _normalize(k)
        for k in AI_KEYWORDS
        if " " not in k and "-" not in k
    }

    # "ia" como palavra inteira
    if "ia" in words:
        return True

    for kw in single_word_keywords:
        if kw == "ia":
            continue
        if kw in words:
            return True
        if kw in normalized:
            return True

    return False


def classify_message(text: str) -> dict:
    """
    Classifica a mensagem do usuário.

    Returns:
        dict com keys: allowed (bool), reason (str), response (str|None)
    """
    if is_malicious_request(text):
        return {
            "allowed": False,
            "reason": "malicious",
            "response": None,
        }

    if is_ai_related(text):
        return {
            "allowed": True,
            "reason": "ai_topic",
            "response": None,
        }

    return {
        "allowed": False,
        "reason": "out_of_domain",
        "response": OUT_OF_DOMAIN_MESSAGE,
    }
