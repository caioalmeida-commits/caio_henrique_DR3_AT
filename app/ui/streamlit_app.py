import streamlit as st

from app.core.config import DEFAULT_MATCH_ID, gemini_api_key
from app.core.errors import AppError
from app.ui import views
from app.ui.data import cached_context, cached_match

st.set_page_config(page_title="Análise de partidas", page_icon="⚽", layout="wide")
st.title("⚽ Análise de partidas de futebol")

with st.sidebar:
    with st.form("partida"):
        typed_id = st.number_input("ID da partida (StatsBomb)", min_value=1, value=DEFAULT_MATCH_ID, step=1)
        if st.form_submit_button("Carregar partida", type="primary"):
            st.session_state.match_id = int(typed_id)
    st.caption(f"Exemplo: {DEFAULT_MATCH_ID} (Argentina x France)")
    if not gemini_api_key():
        st.warning("Sem GOOGLE_API_KEY: os textos com LLM e o agente ficam indisponíveis.")

match_id = st.session_state.get("match_id", DEFAULT_MATCH_ID)
try:
    match = cached_match(match_id)
except AppError as error:
    st.error(error.message)
    st.stop()

context = cached_context(match_id)
home, away = match.teams
score = match.score()
left, middle, right = st.columns(3)
left.metric(home, score[home])
middle.metric(away, score[away])
right.metric("Vencedor", context["vencedor"].capitalize() if context["vencedor"] == "empate" else context["vencedor"])
if context["placar_penaltis"]:
    st.caption(f"Pênaltis: {context['placar_penaltis']}")

tabs = {
    "Visão geral": views.overview,
    "Explorar eventos": views.explorer,
    "Jogadores": views.players,
    "Comparação": views.comparison,
    "Resumo e narração": views.narratives,
    "Agente": views.chat,
}
for tab, view in zip(st.tabs(list(tabs)), tabs.values()):
    with tab:
        view(match)
