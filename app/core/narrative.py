from app.core import prompts
from app.core.events import match_context
from app.core.llm import generate
from app.core.match import Match


def summarize_match(match: Match) -> str:
    return generate(prompts.SUMMARY_PROMPT, match_context(match))


def narrate_match(match: Match, style: str) -> str:
    system_prompt = prompts.NARRATION_PROMPT.format(style=prompts.NARRATION_STYLES[style])
    return generate(system_prompt, match_context(match))


def analyze_player(match: Match, profile: dict) -> str:
    data = {"placar": match.score(), "jogador": profile}
    return generate(prompts.PLAYER_PROMPT, data)
