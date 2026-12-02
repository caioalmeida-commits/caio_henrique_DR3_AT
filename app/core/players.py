import unicodedata

import pandas as pd

from app.core.errors import AmbiguousPlayerError, PlayerNotFoundError
from app.core.events import category_mask
from app.core.match import PERIOD_START, SHOOTOUT, Match

STATS = {
    "minutos_jogados": "Minutos jogados",
    "passes": "Passes",
    "passes_completos": "Passes completos",
    "precisao_passes_pct": "Precisão de passe (%)",
    "passes_para_finalizacao": "Passes para finalização",
    "finalizacoes": "Finalizações",
    "finalizacoes_no_gol": "Finalizações no gol",
    "gols": "Gols",
    "assistencias": "Assistências",
    "xg": "xG",
    "desarmes": "Desarmes",
    "interceptacoes": "Interceptações",
    "recuperacoes": "Recuperações de bola",
    "dribles_certos": "Dribles certos",
    "faltas_cometidas": "Faltas cometidas",
    "faltas_sofridas": "Faltas sofridas",
    "cartoes_amarelos": "Cartões amarelos",
    "cartoes_vermelhos": "Cartões vermelhos",
}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower().strip()


def squad(match: Match) -> list[dict]:
    players = []
    for team, rows in match.lineups.items():
        for row in rows.itertuples():
            players.append({
                "nome_completo": row.player_name,
                "nome": match.name(row.player_name),
                "time": team,
                "camisa": int(row.jersey_number),
                "posicao": row.positions[0]["position"] if row.positions else None,
            })
    return players


def find_player(match: Match, query: str) -> dict:
    wanted = _normalize(query)
    players = squad(match)
    names = {p["nome_completo"]: (_normalize(p["nome_completo"]), _normalize(p["nome"])) for p in players}
    found = [p for p in players if wanted in names[p["nome_completo"]]]
    if not found and wanted:
        found = [
            p for p in players
            if any(set(wanted.split()) <= set(name.split()) for name in names[p["nome_completo"]])
        ]
    if len(found) > 1:
        played = [p for p in found if minutes_played(match, p["nome_completo"]) > 0]
        found = played or found
    if not found:
        raise PlayerNotFoundError(f"Jogador '{query}' não está na partida {match.match_id}.")
    if len(found) > 1:
        options = ", ".join(f"{p['nome_completo']} ({p['time']})" for p in found)
        raise AmbiguousPlayerError(f"Mais de um jogador corresponde a '{query}': {options}.")
    return found[0]


def _period_lengths(match: Match) -> dict[int, int]:
    events = match.events[match.events["period"] != SHOOTOUT]
    seconds = events["minute"] * 60 + events["second"]
    return {int(p): int(s.max()) - PERIOD_START[int(p)] * 60 for p, s in seconds.groupby(events["period"])}


def _elapsed(lengths: dict, row: pd.Series) -> int:
    period = int(row["period"])
    before = sum(length for p, length in lengths.items() if p < period)
    return before + int(row["minute"]) * 60 + int(row["second"]) - PERIOD_START[period] * 60


def minutes_played(match: Match, player: str, period: int | None = None) -> int:
    events = match.events[match.events["period"] != SHOOTOUT]
    lengths = _period_lengths(match)
    total = sum(lengths.values())
    start = None
    for tactics in events.loc[events["type"] == "Starting XI", "tactics"]:
        if any(item["player"]["name"] == player for item in tactics["lineup"]):
            start = 0
    entered = events[(events["type"] == "Substitution") & (events["substitution_replacement"] == player)]
    if start is None and not entered.empty:
        start = _elapsed(lengths, entered.iloc[0])
    if start is None:
        return 0
    own = events[events["player"] == player]
    sent_off = own["foul_committed_card"].isin(["Red Card", "Second Yellow"]) | own[
        "bad_behaviour_card"].isin(["Red Card", "Second Yellow"])
    exits = own[(own["type"] == "Substitution") | sent_off]
    end = _elapsed(lengths, exits.iloc[0]) if not exits.empty else total
    if period:
        period_start = sum(length for p, length in lengths.items() if p < period)
        start = max(start, period_start)
        end = min(end, period_start + lengths.get(period, 0))
    return max(0, round((end - start) / 60))


def player_stats(match: Match, player: str, period: int | None = None) -> dict:
    events = match.events[(match.events["player"] == player) & (match.events["period"] != SHOOTOUT)]
    if period:
        events = events[events["period"] == period]
    passes = events[events["type"] == "Pass"]
    shots = events[events["type"] == "Shot"]
    completed = int(passes["pass_outcome"].isna().sum())
    cards = pd.concat([events["foul_committed_card"], events["bad_behaviour_card"]]).dropna()

    def count(category: str) -> int:
        return int(category_mask(events, category).sum())

    return {
        "minutos_jogados": minutes_played(match, player, period),
        "passes": len(passes),
        "passes_completos": completed,
        "precisao_passes_pct": round(100 * completed / len(passes), 1) if len(passes) else 0.0,
        "passes_para_finalizacao": int((passes["pass_shot_assist"].eq(True) | passes["pass_goal_assist"].eq(True)).sum()),
        "finalizacoes": len(shots),
        "finalizacoes_no_gol": int(shots["shot_outcome"].isin(["Goal", "Saved", "Saved to Post"]).sum()),
        "gols": int((shots["shot_outcome"] == "Goal").sum()),
        "assistencias": count("assistencia"),
        "xg": round(float(shots["shot_statsbomb_xg"].sum()), 2),
        "desarmes": count("desarme"),
        "interceptacoes": count("interceptacao"),
        "recuperacoes": int(((events["type"] == "Ball Recovery") & ~events["ball_recovery_recovery_failure"].eq(True)).sum()),
        "dribles_certos": int(((events["type"] == "Dribble") & (events["dribble_outcome"] == "Complete")).sum()),
        "faltas_cometidas": count("falta"),
        "faltas_sofridas": int((events["type"] == "Foul Won").sum()),
        "cartoes_amarelos": int(cards.isin(["Yellow Card", "Second Yellow"]).sum()),
        "cartoes_vermelhos": int(cards.isin(["Red Card", "Second Yellow"]).sum()),
    }


def player_profile(match: Match, query: str, period: int | None = None) -> dict:
    player = find_player(match, query)
    return {**player, "estatisticas": player_stats(match, player["nome_completo"], period)}


def players_table(match: Match, period: int | None = None) -> pd.DataFrame:
    rows = []
    for player in squad(match):
        if minutes_played(match, player["nome_completo"], period) == 0:
            continue
        stats = player_stats(match, player["nome_completo"], period)
        rows.append({"nome_completo": player["nome_completo"], "jogador": player["nome"],
                     "time": player["time"], **stats})
    return pd.DataFrame(rows, columns=["nome_completo", "jogador", "time", *STATS])


def ranking(match: Match, stat: str, period: int | None = None, top: int = 5) -> list[dict]:
    table = players_table(match, period).sort_values(stat, ascending=False)
    if table.empty:
        return []
    cutoff = table[stat].iloc[min(top, len(table)) - 1]
    table = table[table[stat] >= cutoff] if cutoff > 0 else table[table[stat] > 0]
    return table[["jogador", "time", stat]].to_dict("records")
