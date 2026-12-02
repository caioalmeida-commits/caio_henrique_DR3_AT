from fastapi import APIRouter

from app.api import schemas
from app.core.errors import LLMError, LLMNotConfiguredError
from app.core.events import match_context
from app.core.match import load_match
from app.core.narrative import analyze_player, narrate_match, summarize_match
from app.core.players import player_profile

ERRORS = {
    404: {"model": schemas.ErrorResponse, "description": "Partida ou jogador não encontrado"},
    502: {"model": schemas.ErrorResponse, "description": "Falha no StatsBomb ou no LLM"},
    503: {"model": schemas.ErrorResponse, "description": "LLM sem chave de API"},
}

router = APIRouter(responses=ERRORS)


@router.post("/match_summary", response_model=schemas.MatchSummaryResponse,
             summary="Sumarização de uma partida")
def match_summary(request: schemas.MatchSummaryRequest):
    """Identifica os eventos principais e gera um resumo descritivo com o LLM."""
    match = load_match(request.match_id)
    return {**match_context(match), "match_id": request.match_id, "sumarizacao": summarize_match(match)}


@router.post("/player_profile", response_model=schemas.PlayerProfileResponse,
             summary="Perfil detalhado de um jogador",
             responses={409: {"model": schemas.ErrorResponse, "description": "Nome ambíguo"}})
def get_player_profile(request: schemas.PlayerProfileRequest):
    """Retorna as estatísticas do jogador. Se o LLM falhar, as estatísticas voltam com um aviso."""
    match = load_match(request.match_id)
    profile = player_profile(match, request.player_name)
    analysis, warning = None, None
    if request.include_analysis:
        try:
            analysis = analyze_player(match, profile)
        except (LLMError, LLMNotConfiguredError) as error:
            warning = f"Análise indisponível: {error.message}"
    return {**profile, "match_id": request.match_id, "analise": analysis, "aviso": warning}


@router.post("/match_narration", response_model=schemas.MatchNarrationResponse,
             summary="Narração personalizada de uma partida")
def match_narration(request: schemas.MatchNarrationRequest):
    """Narra a partida no estilo escolhido: formal, humoristico ou tecnico."""
    match = load_match(request.match_id)
    narration = narrate_match(match, request.style.value)
    return {**match_context(match), "match_id": request.match_id, "estilo": request.style,
            "narracao": narration}
