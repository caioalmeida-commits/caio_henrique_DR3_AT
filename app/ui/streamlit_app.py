import pandas as pd
import streamlit as st

from app.core.config import DEFAULT_MATCH_ID
from app.core.errors import AppError
from app.core.events import match_context
from app.core.match import load_match
from app.core.players import STATS, player_profile, squad

st.set_page_config(page_title="Análise de partidas", page_icon="⚽", layout="wide")
st.title("⚽ Análise de partidas de futebol")

with st.sidebar.form("partida"):
    typed_id = st.number_input("ID da partida (StatsBomb)", min_value=1, value=DEFAULT_MATCH_ID, step=1)
    if st.form_submit_button("Carregar partida", type="primary"):
        st.session_state.match_id = int(typed_id)

match_id = st.session_state.get("match_id", DEFAULT_MATCH_ID)
try:
    with st.spinner("Carregando a partida..."):
        match = load_match(match_id)
except AppError as error:
    st.error(error.message)
    st.stop()

context = match_context(match)
home, away = match.teams
score = match.score()
left, right = st.columns(2)
left.metric(home, score[home])
right.metric(away, score[away])
if context["placar_penaltis"]:
    st.caption(f"Pênaltis: {context['placar_penaltis']}")

events_tab, player_tab = st.tabs(["Eventos principais", "Perfil de jogador"])

with events_tab:
    st.dataframe(pd.DataFrame(context["eventos_principais"]), hide_index=True, width="stretch")

with player_tab:
    options = {f"{p['nome']} ({p['time']})": p["nome_completo"] for p in squad(match)}
    chosen = st.selectbox("Jogador", options)
    profile = player_profile(match, options[chosen])
    st.subheader(profile["nome_completo"])
    columns = st.columns(4)
    for column, stat in zip(columns, ["minutos_jogados", "passes", "finalizacoes", "desarmes"]):
        column.metric(STATS[stat], profile["estatisticas"][stat])
    table = pd.DataFrame(
        [(label, profile["estatisticas"][key]) for key, label in STATS.items()],
        columns=["Estatística", "Valor"],
    )
    st.dataframe(table, hide_index=True, width="stretch")
