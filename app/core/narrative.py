from app.core import prompts
from app.core.events import match_context
from app.core.llm import generate
from app.core.match import Match


def _match_data(match: Match) -> dict:
    context = match_context(match)
    by_period = {}
    for event in context.pop("eventos_principais"):
        by_period.setdefault(event.pop("periodo"), []).append(event)
    return {**context, "eventos_principais_por_periodo": by_period}


def summarize_match(match: Match) -> str:
    return generate(prompts.SUMMARY_PROMPT, _match_data(match))


def narrate_match(match: Match, style: str) -> str:
    system_prompt = prompts.NARRATION_PROMPT.format(style=prompts.NARRATION_STYLES[style])
    return generate(system_prompt, _match_data(match))


def analyze_player(match: Match, profile: dict) -> str:
    data = {"placar": match.score(), "jogador": profile}
    return generate(prompts.PLAYER_PROMPT, data)
