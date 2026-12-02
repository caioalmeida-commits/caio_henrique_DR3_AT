import json
from functools import lru_cache

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core import prompts
from app.core.config import gemini_api_key, gemini_model
from app.core.errors import LLMError, LLMNotConfiguredError


@lru_cache(maxsize=1)
def _build_model(api_key: str, model: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=model, api_key=api_key, timeout=60, max_retries=2)


def get_model() -> ChatGoogleGenerativeAI:
    api_key = gemini_api_key()
    if not api_key:
        raise LLMNotConfiguredError("Defina GOOGLE_API_KEY no ambiente ou no arquivo .env.")
    return _build_model(api_key, gemini_model())


def llm_failure(error: Exception) -> LLMError:
    text = str(error)
    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        reason = "Limite de uso do modelo atingido. Aguarde e tente de novo."
    elif any(code in text for code in ("401", "403", "API_KEY_INVALID", "API key not valid")):
        reason = "Chave de API recusada pelo modelo."
    elif "404" in text or "NOT_FOUND" in text:
        reason = f"Modelo '{gemini_model()}' não disponível. Ajuste GEMINI_MODEL."
    else:
        reason = f"Falha ao consultar o modelo ({type(error).__name__})."
    return LLMError(reason)


def generate(system_prompt: str, data: dict) -> str:
    model = get_model()
    content = prompts.DATA_TEMPLATE.format(data=json.dumps(data, ensure_ascii=False))
    try:
        answer = model.invoke([SystemMessage(system_prompt), HumanMessage(content)])
    except Exception as error:
        raise llm_failure(error) from error
    text = str(answer.text).strip()
    if not text:
        raise LLMError("O modelo devolveu uma resposta vazia.")
    return text
