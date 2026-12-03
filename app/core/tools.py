import json
from typing import Literal

from langchain_core.tools import tool

from app.core.errors import AppError
from app.core.events import CATEGORIES, list_events, match_context
from app.core.match import Match
from app.core.players import STATS, find_player, player_profile, ranking

Stat = Literal[tuple(STATS)]
Category = Literal[tuple(CATEGORIES)]
MAX_EVENTS = 40


def _json(data) -> str:
    return json.dumps(data, ensure_ascii=False)


def build_tools(match: Match) -> list:
    @tool
    def visao_geral() -> str:
        """Placar, vencedor, eventos principais, disputa de pênaltis e estatísticas dos times."""
        return _json(match_context(match))

    @tool
    def consultar_eventos(tipo: Category, jogador: str = "", time: str = "", periodo: int = 0) -> str:
        """Lista e conta eventos de um tipo, com filtro opcional por jogador, time e período.
        periodo: 0 = todos, 1 e 2 = tempos normais, 3 e 4 = cada tempo da prorrogação,
        5 = disputa de pênaltis, 6 = prorrogação inteira.
        time: um dos dois times da partida, escrito como em visao_geral."""
        if time and time not in match.teams:
            return f"Time inválido. Times da partida: {', '.join(match.teams)}."
        try:
            player = find_player(match, jogador)["nome_completo"] if jogador else None
        except AppError as error:
            return error.message
        found = list_events(match, tipo, player, time or None, periodo or None)
        per_team = {team: sum(e["time"] == team for e in found) for team in match.teams}
        return _json({"total": len(found), "total_por_time": per_team, "eventos": found[:MAX_EVENTS],
                      "lista_cortada": len(found) > MAX_EVENTS})

    @tool
    def ranking_jogadores(estatistica: Stat, periodo: int = 0, quantidade: int = 5) -> str:
        """Ranking dos jogadores em uma estatística, incluindo empates.
        periodo: 0 = partida toda, 1 e 2 = tempos normais, 3 e 4 = cada tempo da prorrogação,
        6 = prorrogação inteira."""
        found = ranking(match, estatistica, periodo or None, max(1, min(quantidade, 20)))
        return _json(found) if found else "Nenhum jogador registrou essa estatística no período."

    @tool
    def perfil_jogador(jogador: str, periodo: int = 0) -> str:
        """Estatísticas de um jogador. periodo: 0 = partida toda, 1 a 4 = um período, 6 = prorrogação inteira."""
        try:
            return _json(player_profile(match, jogador, periodo or None))
        except AppError as error:
            return error.message

    @tool
    def comparar_jogadores(jogador_a: str, jogador_b: str, periodo: int = 0) -> str:
        """Compara as estatísticas de dois jogadores. periodo: 0 = partida toda, 1 a 4 = um período, 6 = prorrogação inteira."""
        try:
            first = player_profile(match, jogador_a, periodo or None)
            second = player_profile(match, jogador_b, periodo or None)
        except AppError as error:
            return error.message
        difference = {k: round(first["estatisticas"][k] - second["estatisticas"][k], 2) for k in STATS}
        return _json({"jogador_a": first, "jogador_b": second, "diferenca_a_menos_b": difference})

    return [visao_geral, consultar_eventos, ranking_jogadores, perfil_jogador, comparar_jogadores]
