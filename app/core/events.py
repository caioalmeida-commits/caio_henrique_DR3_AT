import pandas as pd

from app.core.match import CARD_NAMES, PERIOD_NAMES, SHOOTOUT, Match, minute_label, period_numbers

CATEGORIES = ["gol", "assistencia", "cartao", "substituicao", "finalizacao", "passe",
              "desarme", "interceptacao", "falta", "drible"]
MAIN_TYPES = ["Gol", "Gol contra", "Pênalti perdido", "Cartão amarelo", "Segundo amarelo",
              "Cartão vermelho", "Substituição"]


def category_mask(events: pd.DataFrame, category: str) -> pd.Series:
    kind = events["type"]
    masks = {
        "gol": ((kind == "Shot") & (events["shot_outcome"] == "Goal")) | (kind == "Own Goal For"),
        "assistencia": events["pass_goal_assist"].eq(True),
        "cartao": events["foul_committed_card"].notna() | events["bad_behaviour_card"].notna(),
        "substituicao": kind == "Substitution",
        "finalizacao": kind == "Shot",
        "passe": kind == "Pass",
        "desarme": (kind == "Duel") & (events["duel_type"] == "Tackle"),
        "interceptacao": kind == "Interception",
        "falta": kind == "Foul Committed",
        "drible": kind == "Dribble",
    }
    return masks[category].fillna(False).astype(bool)


def describe_event(match: Match, row: pd.Series, category: str) -> dict:
    detail = ""
    if category == "gol":
        if row["type"] == "Own Goal For":
            detail = "gol contra a favor"
        elif row["period"] == SHOOTOUT:
            detail = "disputa de pênaltis"
        elif row["shot_type"] == "Penalty":
            detail = "pênalti"
    elif category == "cartao":
        card = match.card_of(row)
        detail = CARD_NAMES.get(card, card)
    elif category == "substituicao":
        detail = f"entrou {match.name(row['substitution_replacement'])}"
    elif category == "finalizacao":
        detail = f"resultado: {row['shot_outcome']} | xG {row['shot_statsbomb_xg']:.2f}"
    elif category == "passe":
        detail = "completo" if pd.isna(row["pass_outcome"]) else "errado"
    return {
        "periodo": PERIOD_NAMES[int(row["period"])],
        "minuto": minute_label(int(row["period"]), int(row["minute"])),
        "time": row["team"],
        "jogador": match.name(row["player"]),
        "detalhe": detail,
    }


def list_events(match: Match, category: str, player: str | None = None,
                team: str | None = None, period: int | None = None) -> list[dict]:
    events = match.events[category_mask(match.events, category)]
    if player:
        events = events[events["player"] == player]
    if team:
        events = events[events["team"] == team]
    if period:
        events = events[events["period"].isin(period_numbers(period))]
    return [describe_event(match, row, category) for _, row in events.iterrows()]


def _assistant_of(match: Match, shot: pd.Series) -> str | None:
    if pd.isna(shot["shot_key_pass_id"]):
        return None
    key_pass = match.events[match.events["id"] == shot["shot_key_pass_id"]]
    if key_pass.empty or not key_pass["pass_goal_assist"].eq(True).iloc[0]:
        return None
    return match.name(key_pass["player"].iloc[0])


def main_events(match: Match) -> list[dict]:
    found = []
    for _, row in match.events.iterrows():
        period = int(row["period"])
        if period == SHOOTOUT:
            continue
        kinds = []
        assistant = None
        if row["type"] == "Shot" and row["shot_outcome"] == "Goal":
            detail = "de pênalti" if row["shot_type"] == "Penalty" else ""
            assistant = _assistant_of(match, row)
            kinds.append(("Gol", detail))
        elif row["type"] == "Own Goal For":
            kinds.append(("Gol contra", "a favor deste time"))
        elif row["type"] == "Shot" and row["shot_type"] == "Penalty":
            kinds.append(("Pênalti perdido", ""))
        card = match.card_of(row)
        if card:
            kinds.append((CARD_NAMES.get(card, card), ""))
        if row["type"] == "Substitution":
            kinds.append(("Substituição", f"entrou {match.name(row['substitution_replacement'])}"))
        for kind, detail in kinds:
            found.append({
                "periodo": PERIOD_NAMES[period],
                "minuto": minute_label(period, int(row["minute"])),
                "tipo": kind,
                "time": row["team"],
                "jogador": match.name(row["player"]),
                "assistencia": assistant if kind == "Gol" else None,
                "detalhe": detail,
            })
    return found


def shootout_kicks(match: Match) -> list[dict]:
    kicks = match.events[(match.events["period"] == SHOOTOUT) & (match.events["type"] == "Shot")]
    return [{"time": row["team"], "jogador": match.name(row["player"]),
             "converteu": row["shot_outcome"] == "Goal"} for _, row in kicks.iterrows()]


def team_stats(match: Match) -> dict:
    events = match.events[match.events["period"] != SHOOTOUT]
    result = {}
    for team in match.teams:
        own = events[events["team"] == team]
        passes = own[own["type"] == "Pass"]
        shots = own[own["type"] == "Shot"]
        completed = int(passes["pass_outcome"].isna().sum())
        result[team] = {
            "passes": len(passes),
            "passes_completos": completed,
            "precisao_passes_pct": round(100 * completed / len(passes), 1) if len(passes) else 0.0,
            "finalizacoes": len(shots),
            "finalizacoes_no_gol": int(shots["shot_outcome"].isin(["Goal", "Saved", "Saved to Post"]).sum()),
            "xg": round(float(shots["shot_statsbomb_xg"].sum()), 2),
            "desarmes": int(category_mask(own, "desarme").sum()),
            "interceptacoes": int(category_mask(own, "interceptacao").sum()),
            "faltas": int(category_mask(own, "falta").sum()),
            "cartoes": int(category_mask(own, "cartao").sum()),
        }
    return result


def match_context(match: Match) -> dict:
    score = match.score()
    home, away = match.teams
    return {
        "time_mandante": home,
        "time_visitante": away,
        "placar": f"{home} {score[home]} x {score[away]} {away}",
        "placar_penaltis": (
            f"{home} {p[home]} x {p[away]} {away}" if (p := match.penalty_score()) else None
        ),
        "vencedor": match.winner() or "empate",
        "eventos_principais": main_events(match),
        "cobrancas_disputa_penaltis": shootout_kicks(match),
        "estatisticas_times": team_stats(match),
        "sobre_as_estatisticas": "Totais da partida inteira, sem a disputa de pênaltis. passes = tentados.",
    }
