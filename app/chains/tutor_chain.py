"""
Chain LangChain do Tutor IA.

Monta: ChatPromptTemplate (system + histórico) → LLM (Groq ou Gemini)
"""
import logging
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.config import Settings, get_settings
from app.prompts.tutor_prompt import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def history_to_langchain_messages(
    history: list[dict[str, str]],
) -> list[BaseMessage]:
    """Converte histórico do MongoDB para mensagens LangChain."""
    messages: list[BaseMessage] = []
    for msg in history:
        role = msg.get("role")
        content = msg.get("content", "")
        if not content:
            continue
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    return messages


def _build_llm(settings: Settings):
    """Cria o LLM baseado no provider configurado."""
    if settings.llm_provider == "groq":
        from langchain_groq import ChatGroq

        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY não configurada. "
                "Obtenha em https://console.groq.com/keys"
            )
        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=0.7,
            max_tokens=int(settings.gemini_max_tokens),
        )
    else:
        from langchain_google_genai import ChatGoogleGenerativeAI

        if not settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY não configurada. "
                "Obtenha em https://aistudio.google.com/apikey"
            )
        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.7,
            max_output_tokens=settings.gemini_max_tokens,
        )


def build_tutor_chain(settings: Settings | None = None):
    """
    Cria a chain LCEL: prompt | llm

    Returns:
        tuple (chain, settings) para uso em generate_reply
    """
    settings = settings or get_settings()
    llm = _build_llm(settings)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("history"),
            ("human", "{input}"),
        ]
    )

    chain = prompt | llm
    return chain, settings


def invoke_tutor_chain(
    user_message: str,
    history: list[dict[str, str]] | None = None,
    settings: Settings | None = None,
) -> str:
    """
    Executa a chain com histórico e retorna texto da resposta.
    """
    chain, settings = build_tutor_chain(settings)
    history = history or []
    lc_history = history_to_langchain_messages(
        history[-settings.history_limit :]
    )

    response = chain.invoke(
        {
            "input": user_message,
            "history": lc_history,
        }
    )

    # ChatGoogleGenerativeAI retorna AIMessage
    if hasattr(response, "content"):
        content = response.content
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = [
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and block.get("text")
            ]
            return "".join(parts) or str(content)
    return str(response)
