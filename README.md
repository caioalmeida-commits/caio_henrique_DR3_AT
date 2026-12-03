# DR3 AT — Análise de partidas de futebol

## Descrição e objetivo

Minha aplicação analisa partidas de futebol com os dados abertos do StatsBomb e o modelo Gemini. O objetivo é mostrar o perfil dos jogadores, resumir os eventos da partida e narrar o jogo em estilos diferentes. Fiz em duas abordagens independentes que usam o mesmo núcleo:

- **FastAPI + LLM:** API com sumarização, perfil de jogador e narração.
- **Streamlit + LangChain:** interface com filtros, gráficos, comparação de jogadores e um agente ReAct.

## Estrutura

```
app/
  core/   dados do StatsBomb, estatísticas, prompts, LLM e agente
  api/    rotas e esquemas Pydantic
  ui/     interface Streamlit
docs/     documentação da API, do LLM e imagens
```

## Configuração

Preciso de Python 3.10 ou superior e de uma chave do [Google AI Studio](https://aistudio.google.com/apikey).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crio um arquivo `.env` na raiz (ele não vai para o Git):

```
GOOGLE_API_KEY=minha-chave
GEMINI_MODEL=gemini-3.8-flash
GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite
```

As duas variáveis de modelo são opcionais. O reserva é usado quando o principal está sobrecarregado ou sem cota.

## Execução

Os comandos são rodados na raiz do projeto.

API (documentação interativa em http://127.0.0.1:8000/docs):

```powershell
python -m uvicorn app.api.main:app --reload
```

Interface:

```powershell
python -m streamlit run app/ui/streamlit_app.py
```

## Exemplos de entrada e saída

Os exemplos usam a partida `3869685` (Argentina x France). Outros IDs podem ser consultados nos [dados abertos do StatsBomb](https://github.com/statsbomb/open-data).

### Dados brutos

```python
from app.core.match_data import get_match_raw_data

get_match_raw_data(3869685)
```

Saída: um DataFrame com 4407 eventos e 94 colunas. Trecho:

```
 index  period    timestamp          type      team                    player
     1       1 00:00:00.000   Starting XI Argentina                       NaN
     5       1 00:00:00.578          Pass    France         Antoine Griezmann
     6       1 00:00:01.554 Ball Receipt*    France Aurélien Djani Tchouaméni
```

### Perfil de jogador

Entrada (`POST /player_profile`):

```json
{"match_id": 3869685, "player_name": "Lionel Messi", "include_analysis": false}
```

Saída:

```json
{
  "match_id": 3869685,
  "nome": "Lionel Messi",
  "nome_completo": "Lionel Andrés Messi Cuccittini",
  "time": "Argentina",
  "camisa": 10,
  "posicao": "Right Wing",
  "estatisticas": {
    "minutos_jogados": 141, "passes": 60, "passes_completos": 49, "precisao_passes_pct": 81.7,
    "passes_para_finalizacao": 2, "finalizacoes": 5, "finalizacoes_no_gol": 4, "gols": 2,
    "assistencias": 0, "xg": 1.46, "desarmes": 2, "interceptacoes": 0, "recuperacoes": 5,
    "dribles_certos": 0, "faltas_cometidas": 2, "faltas_sofridas": 2,
    "cartoes_amarelos": 0, "cartoes_vermelhos": 0
  },
  "analise": null,
  "aviso": null
}
```

Os minutos incluem os acréscimos, e a disputa de pênaltis não entra nas estatísticas.

### Sumarização

Entrada (`POST /match_summary`):

```json
{"match_id": 3869685}
```

A saída traz o placar (`Argentina 3 x 3 France`, pênaltis `Argentina 4 x 2 France`), a lista `eventos_principais` e o texto em `sumarizacao`. Dois itens da lista:

```json
[
  {"periodo": "1º tempo", "minuto": "23'", "tipo": "Gol", "time": "Argentina",
   "jogador": "Lionel Messi", "assistencia": null, "detalhe": "de pênalti"},
  {"periodo": "1º tempo", "minuto": "36'", "tipo": "Gol", "time": "Argentina",
   "jogador": "Ángel Di María", "assistencia": "Alexis MacAllister", "detalhe": ""}
]
```

### Narração

Entrada (`POST /match_narration`), com `style` igual a `formal`, `humoristico` ou `tecnico`:

```json
{"match_id": 3869685, "style": "humoristico"}
```

A saída traz o placar, o `estilo` e o texto em `narracao`.

### Agente ReAct

Na aba **Agente**, pergunto por exemplo:

| Pergunta | Ferramenta esperada | Dado que a ferramenta devolve |
|---|---|---|
| Quem deu mais passes na partida? | `ranking_jogadores` | Enzo Fernandez, 94 passes |
| Qual jogador teve mais finalizações no primeiro tempo? | `ranking_jogadores` (período 1) | Alexis MacAllister e Ángel Di María, 2 cada |
| Compare Messi e Mbappé | `comparar_jogadores` | Messi: 60 passes e 2 gols; Mbappé: 27 passes e 3 gols |

### Interface

![Visão geral](docs/imagens/visao_geral.png)

![Filtros de eventos](docs/imagens/eventos.png)

![Perfil de jogador](docs/imagens/jogador.png)

![Comparação](docs/imagens/comparacao.png)

## Documentação

- [API](docs/api.md)
- [Prompts e agente](docs/llm.md)
