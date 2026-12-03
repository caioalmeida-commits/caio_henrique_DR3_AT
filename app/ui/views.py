import pandas as pd
import streamlit as st

from app.core.agent import ask_agent
from app.core.errors import AppError
from app.core.events import list_events
from app.core.match import PERIOD_NAMES, SHOOTOUT
from app.core.narrative import analyze_player, narrate_match, summarize_match
from app.core.players import STATS, player_profile
from app.ui.data import (CATEGORY_LABELS, EVENT_COLUMNS, cached_context, cached_players,
                         stats_frame)

STYLES = {"Formal": "formal", "Humorístico": "humoristico", "Técnico": "tecnico"}
HIGHLIGHTS = ["minutos_jogados", "passes", "finalizacoes", "desarmes", "gols", "assistencias"]
COMPARE_DEFAULT = ["passes", "passes_completos", "finalizacoes", "finalizacoes_no_gol", "gols",
                   "assistencias", "desarmes", "interceptacoes", "recuperacoes"]
TEAM_LABELS = {"passes": "Passes", "passes_completos": "Passes completos", "precisao_passes_pct": "Precisão de passe (%)",
               "finalizacoes": "Finalizações", "finalizacoes_no_gol": "Finalizações no gol",
               "xg": "xG", "desarmes": "Desarmes", "interceptacoes": "Interceptações",
               "faltas": "Faltas", "cartoes": "Cartões"}


def period_options(match, shootout=False) -> dict:
    numbers = [p for p in match.periods() if shootout or p != SHOOTOUT]
    return {"Partida toda": 0, **{PERIOD_NAMES[p]: p for p in numbers}}


def overview(match):
    context = cached_context(match.match_id)
    st.subheader("Eventos principais")
    kinds = sorted({e["tipo"] for e in context["eventos_principais"]})
    chosen = st.multiselect("Mostrar", kinds, default=kinds, key=f"main_{match.match_id}")
    events = [e for e in context["eventos_principais"] if e["tipo"] in chosen]
    if events:
        st.dataframe(pd.DataFrame(events).fillna("").rename(columns=EVENT_COLUMNS), hide_index=True, width="stretch")
    else:
        st.info("Nenhum evento para os tipos escolhidos.")
    if context["cobrancas_disputa_penaltis"]:
        with st.expander("Disputa de pênaltis"):
            st.dataframe(pd.DataFrame(context["cobrancas_disputa_penaltis"]), hide_index=True)
    st.subheader("Estatísticas dos times")
    table = pd.DataFrame(context["estatisticas_times"]).rename(index=TEAM_LABELS)
    st.dataframe(table, width="stretch")


def explorer(match):
    columns = st.columns(4)
    category = columns[0].selectbox("Tipo de evento", CATEGORY_LABELS, format_func=CATEGORY_LABELS.get)
    team = columns[1].selectbox("Time", ["Todos", *match.teams], key=f"team_{match.match_id}")
    table = cached_players(match.match_id, 0)
    if team != "Todos":
        table = table[table["time"] == team]
    names = dict(zip(table["nome_completo"], table["jogador"]))
    player = columns[2].selectbox("Jogador", ["Todos", *names], format_func=lambda n: names.get(n, n),
                                  key=f"player_{match.match_id}_{team}")
    periods = period_options(match, shootout=True)
    period = columns[3].selectbox("Período", periods, key=f"period_{match.match_id}")
    events = list_events(match, category, None if player == "Todos" else player,
                         None if team == "Todos" else team, periods[period] or None)
    st.metric("Eventos encontrados", len(events))
    if not events:
        st.info("Nenhum evento com esses filtros.")
        return
    frame = pd.DataFrame(events)
    counts = frame.groupby(["periodo", "time"], sort=False).size().reset_index(name="quantidade")
    st.bar_chart(counts.rename(columns={"time": "Time"}), x="periodo", y="quantidade", color="Time",
                 stack=False, sort=False, x_label="Período", y_label="Quantidade")
    st.dataframe(frame.rename(columns=EVENT_COLUMNS),
                 hide_index=True, width="stretch")


def players(match):
    periods = period_options(match)
    period = periods[st.selectbox("Período", periods, key=f"players_period_{match.match_id}")]
    table = cached_players(match.match_id, period)
    names = {row.nome_completo: f"{row.jogador} ({row.time})" for row in table.itertuples()}
    chosen = st.selectbox("Jogador", names, format_func=names.get, key=f"profile_{match.match_id}_{period}")
    profile = player_profile(match, chosen, period or None)
    st.subheader(profile["nome_completo"])
    st.caption(f"{profile['time']} · camisa {profile['camisa']} · {profile['posicao']}")
    for column, key in zip(st.columns(len(HIGHLIGHTS)), HIGHLIGHTS):
        column.metric(STATS[key], profile["estatisticas"][key])
    left, right = st.columns(2)
    frame = stats_frame([profile], [k for k in STATS if k not in ("minutos_jogados", "precisao_passes_pct", "passes", "passes_completos")])
    left.bar_chart(frame, x="Estatística", y=profile["nome"], horizontal=True, sort=False)
    right.dataframe(stats_frame([profile], list(STATS)), hide_index=True, width="stretch", height=420)

    key = f"analysis_{match.match_id}_{chosen}_{period}"
    if st.button("Gerar análise do jogador"):
        _run_llm(key, lambda: analyze_player(match, profile))
    if key in st.session_state:
        st.write(st.session_state[key])

    st.divider()
    st.subheader("Ranking da partida")
    stat = st.selectbox("Estatística", STATS, index=1, format_func=STATS.get)
    top = table.nlargest(10, stat)
    st.bar_chart(top, x="jogador", y=stat, color="time", horizontal=True, sort=f"-{stat}",
                 x_label="", y_label=STATS[stat])
    with st.expander("Tabela com todos os jogadores"):
        st.dataframe(table.drop(columns="nome_completo").rename(columns={"jogador": "Jogador", "time": "Time", **STATS}),
                     hide_index=True, width="stretch")


def comparison(match):
    periods = period_options(match)
    period = periods[st.selectbox("Período", periods, key=f"compare_period_{match.match_id}")]
    table = cached_players(match.match_id, period)
    names = {row.nome_completo: f"{row.jogador} ({row.time})" for row in table.itertuples()}
    options = list(names)
    scorers = table.sort_values(["gols", "finalizacoes"], ascending=False)["nome_completo"].tolist()
    left, right = st.columns(2)
    first = left.selectbox("Jogador A", options, index=options.index(scorers[0]),
                           format_func=names.get, key=f"a_{match.match_id}_{period}")
    second = right.selectbox("Jogador B", options, index=options.index(scorers[1]),
                             format_func=names.get, key=f"b_{match.match_id}_{period}")
    if first == second:
        st.warning("Escolha dois jogadores diferentes.")
        return
    keys = st.multiselect("Estatísticas", list(STATS), default=COMPARE_DEFAULT, format_func=STATS.get)
    if not keys:
        st.info("Escolha ao menos uma estatística.")
        return
    profiles = [player_profile(match, name, period or None) for name in (first, second)]
    frame = stats_frame(profiles, keys)
    st.bar_chart(frame, x="Estatística", y=[p["nome"] for p in profiles], horizontal=True,
                 stack=False, sort=False, height=80 + 55 * len(keys), x_label="", y_label="")
    st.dataframe(frame, hide_index=True, width="stretch")


def narratives(match):
    summary_key = f"summary_{match.match_id}"
    st.subheader("Sumarização")
    if st.button("Gerar sumarização", type="primary"):
        _run_llm(summary_key, lambda: summarize_match(match))
    if summary_key in st.session_state:
        st.write(st.session_state[summary_key])
    st.divider()
    st.subheader("Narração personalizada")
    style = st.radio("Estilo", STYLES, horizontal=True)
    narration_key = f"narration_{match.match_id}_{STYLES[style]}"
    if st.button("Gerar narração"):
        _run_llm(narration_key, lambda: narrate_match(match, STYLES[style]))
    if narration_key in st.session_state:
        st.write(st.session_state[narration_key])


def chat(match):
    st.caption("Exemplos: “Quem deu mais passes na partida?” · “Qual jogador teve mais finalizações no primeiro tempo?”")
    history = st.session_state.setdefault(f"chat_{match.match_id}", [])
    if history and st.button("Limpar conversa"):
        history.clear()
    messages = st.container()
    question = st.chat_input("Pergunte sobre a partida")
    with messages:
        for message in history:
            _show_message(message)
        if not question:
            return
        _show_message({"role": "user", "content": question})
        try:
            with st.spinner("Consultando os dados..."):
                result = ask_agent(match, question, history)
        except AppError as error:
            st.error(error.message)
            return
        reply = {"role": "assistant", "content": result["resposta"], "steps": result["passos"]}
        history.extend([{"role": "user", "content": question}, reply])
        _show_message(reply)


def _show_message(message):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("steps"):
            with st.expander("Passos do agente"):
                for step in message["steps"]:
                    st.markdown(f"**{step['ferramenta']}** `{step['entrada']}`")
                    st.code(step["observacao"][:1500], language="json", wrap_lines=True)


def _run_llm(key, function):
    try:
        with st.spinner("Gerando texto..."):
            st.session_state[key] = function()
    except AppError as error:
        st.session_state.pop(key, None)
        st.error(error.message)
