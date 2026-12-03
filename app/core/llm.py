import json
from functools import lru_cache

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core import prompts
from app.core.config import gemini_api_key, gemini_fallback_model, gemini_model
from app.core.errors import AppError, LLMError, LLMNotConfiguredError


OVERLOAD_CODES = ("503", "UNAVAILABLE", "504", "DEADLINE_EXCEEDED")


@lru_cache(maxsize=2)
def _build_model(api_key: str, model: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=model, api_key=api_key, timeout=60, max_retries=2)


def get_model(name: str | None = None) -> ChatGoogleGenerativeAI:
    api_key = gemini_api_key()
    if not api_key:
        raise LLMNotConfiguredError("Defina GOOGLE_API_KEY no ambiente ou no arquivo .env.")
    return _build_model(api_key, name or gemini_model())


def is_overloaded(error: Exception) -> bool:
    return any(code in str(error) for code in OVERLOAD_CODES)


def is_rate_limited(error: Exception) -> bool:
    return any(code in str(error) for code in ("429", "RESOURCE_EXHAUSTED"))


def llm_failure(error: Exception, model: str) -> LLMError:
    text = str(error)
    if is_rate_limited(error):
        reason = "Limite de uso do modelo atingido. Aguarde e tente de novo."
    elif any(code in text for code in ("401", "403", "API_KEY_INVALID", "API key not valid")):
        reason = "Chave de API recusada pelo modelo."
    elif is_overloaded(error):
        reason = f"Modelo '{model}' sobrecarregado. Tente de novo em alguns minutos."
    elif "404" in text or "NOT_FOUND" in text:
        reason = f"Modelo '{model}' não disponível. Ajuste GEMINI_MODEL."
    else:
        reason = f"Falha ao consultar o modelo ({type(error).__name__})."
    return LLMError(reason)


def run_with_fallback(task):
    """Executa a tarefa no modelo principal e, se ele estiver sobrecarregado ou sem cota, no reserva."""
    names = list(dict.fromkeys([gemini_model(), gemini_fallback_model()]))
    for name in names:
        model = get_model(name)
        try:
            return task(model)
        except AppError:
            raise
        except Exception as error:
            retriable = is_overloaded(error) or is_rate_limited(error)
            if not retriable or name == names[-1]:
                raise llm_failure(error, name) from error


def generate(system_prompt: str, data: dict) -> str:
    content = prompts.DATA_TEMPLATE.format(data=json.dumps(data, ensure_ascii=False))
    messages = [SystemMessage(system_prompt), HumanMessage(content)]
    answer = run_with_fallback(lambda model: model.invoke(messages))
    text = str(answer.text).strip()
    if not text:
        raise LLMError("O modelo devolveu uma resposta vazia.")
    return text
