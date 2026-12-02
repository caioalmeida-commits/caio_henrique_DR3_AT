from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from app.core import llm, prompts
from app.core.errors import LLMError
from app.core.match import Match
from app.core.tools import build_tools

MAX_STEPS = 15


def build_agent(match: Match, model=None):
    system_prompt = prompts.AGENT_PROMPT.format(match=" x ".join(match.teams))
    return create_agent(model or llm.get_model(), tools=build_tools(match), system_prompt=system_prompt)


def ask_agent(match: Match, question: str, history: list[dict] | None = None, model=None) -> dict:
    messages = [
        HumanMessage(m["content"]) if m["role"] == "user" else AIMessage(m["content"])
        for m in history or []
    ]
    messages.append(HumanMessage(question))
    agent = build_agent(match, model)
    try:
        result = agent.invoke({"messages": messages}, {"recursion_limit": MAX_STEPS})
    except GraphRecursionError as error:
        raise LLMError("O agente passou do limite de passos. Reformule a pergunta.") from error
    except Exception as error:
        raise llm.llm_failure(error) from error

    new_messages = result["messages"][len(messages):]
    steps, calls = [], {}
    for message in new_messages:
        if isinstance(message, AIMessage):
            calls.update({call["id"]: call for call in message.tool_calls})
        elif isinstance(message, ToolMessage):
            call = calls.get(message.tool_call_id, {})
            steps.append({"ferramenta": message.name, "entrada": call.get("args", {}),
                          "observacao": str(message.content)})
    answer = str(new_messages[-1].text).strip()
    if not answer:
        raise LLMError("O agente não gerou resposta.")
    return {"resposta": answer, "passos": steps}
