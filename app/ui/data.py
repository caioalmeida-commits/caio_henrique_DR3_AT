import pandas as pd
import streamlit as st

from app.core.events import CATEGORIES, match_context
from app.core.match import load_match
from app.core.players import STATS, players_table

CATEGORY_LABELS = dict(zip(CATEGORIES, [
    "Gols", "Assistências", "Cartões", "Substituições", "Finalizações", "Passes",
    "Desarmes", "Interceptações", "Faltas", "Dribles",
]))

EVENT_COLUMNS = {"periodo": "Período", "minuto": "Minuto", "tipo": "Tipo", "time": "Time",
                 "jogador": "Jogador", "assistencia": "Assistência", "detalhe": "Detalhe"}


@st.cache_resource(show_spinner="Carregando a partida...", max_entries=10)
def cached_match(match_id: int):
    return load_match(match_id)


@st.cache_data(show_spinner=False)
def cached_context(match_id: int) -> dict:
    return match_context(cached_match(match_id))


@st.cache_data(show_spinner="Calculando estatísticas...")
def cached_players(match_id: int, period: int) -> pd.DataFrame:
    return players_table(cached_match(match_id), period or None)


def stats_frame(profiles: list[dict], keys: list[str]) -> pd.DataFrame:
    return pd.DataFrame(
        [{"Estatística": STATS[k], **{p["nome"]: p["estatisticas"][k] for p in profiles}} for k in keys]
    )
