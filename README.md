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
git clone https://github.com/caioalmeida-commits/caio_henrique_DR3_AT.git
cd caio_henrique_DR3_AT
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

Com `"include_analysis": true`, o campo `analise` vem preenchido:

> Atuando como ponta-direita e em campo por 141 minutos, Lionel Messi teve uma participação decisiva no empate em 3 a 3 da Argentina contra a France, balançando as redes 2 vezes em suas 5 finalizações, sendo 4 delas no gol e acumulando 1.46 de xG. Na articulação ofensiva, o camisa 10 distribuiu 60 passes com 49 acertos (81.7% de precisão) e ainda contribuiu com 2 passes para finalização. Além do impacto no ataque, o argentino ajudou na recomposição defensiva ao registrar 2 desarmes e 5 recuperações durante a partida.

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

Texto de `sumarizacao`:

> Argentina e France terminaram a partida em um emocionante empate em 3 a 3. Os gols da Argentina foram marcados por Lionel Messi (aos 23' de pênalti e aos 108') e Ángel Di María (aos 36', com assistência de Alexis MacAllister). Pela France, Kylian Mbappé balançou as redes aos 80' (de pênalti), aos 81' (com assistência de Marcus Thuram) e aos 118' (de pênalti). Na disputa de pênaltis, a Argentina venceu a France por 4 a 2, com conversões de Lionel Messi, Paulo Dybala, Leandro Paredes e Gonzalo Montiel, enquanto pela France apenas Kylian Mbappé e Randal Kolo converteram.
>
> O confronto contou com diversos cartões amarelos. Pela Argentina, receberam advertências Enzo Fernandez, Marcos Acuña, Leandro Paredes e Gonzalo Montiel. Pela France, os cartões amarelos foram para Adrien Rabiot, Marcus Thuram e Olivier Giroud.

### Narração

Entrada (`POST /match_narration`), com `style` igual a `formal`, `humoristico` ou `tecnico`:

```json
{"match_id": 3869685, "style": "humoristico"}
```

A saída traz o placar, o `estilo` e o texto em `narracao`. Saídas dos três estilos:

#### `formal`

> A partida entre Argentina e France terminou em empate em 3 a 3. No primeiro tempo, a Argentina abriu vantagem com Lionel Messi, que marcou de pênalti aos 23 minutos, e com Ángel Di María, que ampliou aos 36 minutos com assistência de Alexis MacAllister. A France realizou substituições ainda na etapa inicial, com a entrada de Randal Kolo no lugar de Ousmane Dembélé e Marcus Thuram na vaga de Olivier Giroud. No acréscimo, aos 45+7 minutos, Enzo Fernandez recebeu cartão amarelo.
>
> No segundo tempo, Adrien Rabiot foi advertido com cartão amarelo aos 55 minutos. A Argentina substituiu Ángel Di María por Marcos Acuña, enquanto a France promoveu as entradas de Eduardo Camavinga e Kingsley Coman nos lugares de Theo Hernández e Antoine Griezmann. A France reagiu na reta final com dois gols de Kylian Mbappé, o primeiro de pênalti aos 80 minutos e o segundo aos 81 minutos, com assistência de Marcus Thuram. O período teve ainda cartões amarelos para Marcus Thuram e Olivier Giroud, da France, e para Marcos Acuña, da Argentina.
>
> Durante a prorrogação, a Argentina marcou o terceiro gol com Lionel Messi aos 108 minutos. A France empatou novamente aos 118 minutos com outro gol de pênalti de Kylian Mbappé. O tempo extra registrou diversas substituições e cartões amarelos aplicados a Leandro Paredes e Gonzalo Montiel. Na disputa por pênaltis, a Argentina venceu a France por 4 a 2, com conversões de Lionel Messi, Paulo Dybala, Leandro Paredes e Gonzalo Montiel, enquanto a France converteu com Kylian Mbappé e Randal Kolo, com cobranças perdidas por Kingsley Coman e Aurélien Tchouaméni.

#### `humoristico`

> Haja coração, amigo leitor! O primeiro tempo começou pegando fogo com a Argentina abrindo o placar aos 23 minutos com Lionel Messi guardando de pênalti, e depois Ángel Di María ampliou aos 36 após assistência de Alexis MacAllister. A France tentou acordar trocando Ousmane Dembélé por Randal Kolo e Olivier Giroud por Marcus Thuram, mas o que pintou antes do intervalo foi só o cartão amarelo para Enzo Fernandez aos 45+7'. Na etapa seguinte, a coisa virou uma montanha-russa maluca: Adrien Rabiot levou amarelo aos 55', a Argentina colocou Marcos Acuña no lugar de Ángel Di María, e a France respondeu colocando Eduardo Camavinga e Kingsley Coman. Quando parecia que o jogo estava resolvido, Kylian Mbappé chamou a responsabilidade, marcou de pênalti aos 80' e emendou outro logo aos 81', com assistência de Marcus Thuram! Para fechar o tempo normal com chave de tensão, Marcus Thuram e Olivier Giroud tomaram amarelo pela France, e Marcos Acuña levou o seu pela Argentina.
>
> A prorrogação foi um verdadeiro teste cardíaco para quem tem colesterol alto! No primeiro tempo extra, Gonzalo Montiel entrou no lugar de Nahuel Molina e Youssouf Fofana substituiu Adrien Rabiot, seguidos pelas entradas de Leandro Paredes e Lautaro Martínez nos lugares de Rodrigo De Paul e Julián Álvarez. No segundo tempo da prorrogação, Lionel Messi achou mais um gol aos 108' para fazer a festa dos hermanos! A France ainda trocou Raphaël Varane por Ibrahima Konaté, Leandro Paredes levou cartão amarelo, Germán Pezzella entrou na vaga de Alexis MacAllister e Gonzalo Montiel também foi amarelado. Mas calma que ainda teve emoção: aos 118', Kylian Mbappé guardou mais um de pênalti, decretando o eletrizante empate em 3 a 3 no placar! Para fechar a barafunda de alterações, Axel Disasi entrou para a France e Paulo Dybala entrou para a Argentina.
>
> A fatura só foi liquidada na marca da cal, na disputa de pênaltis! A Argentina levou a melhor por 4 a 2, com conversões de Lionel Messi, Paulo Dybala, Leandro Paredes e Gonzalo Montiel. Pela France, Kylian Mbappé e Randal Kolo balançaram as redes, mas Kingsley Coman e Aurélien Tchouaméni perderam as cobranças. É a glória albiceleste no sufoco!

#### `tecnico`

> No primeiro tempo, a Argentina impôs superioridade tática e abriu vantagem no placar. Aos 23 minutos, Lionel Messi converteu cobrança de pênalti, inaugurando o marcador. Pouco depois, aos 36 minutos, Ángel Di María ampliou após assistência de Alexis MacAllister. Buscando reverter o cenário adverso, a France realizou substituições ainda na etapa inicial, com as entradas de Randal Kolo no lugar de Ousmane Dembélé e Marcus Thuram na vaga de Olivier Giroud aos 41 e 42 minutos, respectivamente. O período encerrou-se com cartão amarelo para Enzo Fernandez, da Argentina, aos 45+7'.
>
> Durante o segundo tempo, a France reagiu de maneira impressionante na reta final. O período teve o cartão amarelo de Adrien Rabiot aos 55' e alterações nas equipes, com Marcos Acuña substituindo Ángel Di María na Argentina, enquanto Eduardo Camavinga e Kingsley Coman entraram nas vagas de Theo Hernández e Antoine Griezmann na France. Aos 80 minutos, Kylian Mbappé diminuiu em cobrança de pênalti e, logo em seguida, aos 81 minutos, empatou a partida após assistência de Marcus Thuram. O final do tempo regulamentar registrou cartões amarelos para Marcus Thuram e Olivier Giroud, da France, e Marcos Acuña, da Argentina.
>
> A prorrogação foi marcada por intensa movimentação e alternância no marcador. No primeiro tempo extra, ocorreram trocas em ambos os lados, incluindo as entradas de Gonzalo Montiel, Youssouf Fofana, Leandro Paredes e Lautaro Martínez. Já no segundo tempo da prorrogação, a Argentina retomou a liderança aos 108 minutos com novo gol de Lionel Messi. O panorama voltou a se alterar quando, aos 118 minutos, Kylian Mbappé marcou novamente de pênalti, decretando o empate em 3 a 3. O período ainda teve cartões amarelos aplicados a Leandro Paredes e Gonzalo Montiel, além de novas alterações nas equipes.
>
> O confronto refletiu-se nos números totais da partida inteira: a Argentina registrou maior volume ofensivo e de controle, com 693 passes (560 completos, precisão de 80,8%), 20 finalizações (10 no gol) e xG de 2.76, além de 26 desarmes, 13 interceptações, 29 faltas e 4 cartões. Por sua vez, a France totalizou 570 passes (434 certos, precisão de 76,1%), 10 finalizações (5 no gol), xG de 2.27, 31 desarmes, 15 interceptações, 19 faltas e 3 cartões. Com a igualdade mantida no tempo normal e na prorrogação, a definição ocorreu nos pênaltis, onde a Argentina venceu por 4 a 2, com conversões de Lionel Messi, Paulo Dybala, Leandro Paredes e Gonzalo Montiel.

### Agente ReAct

Perguntas feitas na mesma conversa, na ordem:

**Pergunta:** Quem deu mais passes na partida?

Ferramentas usadas: `ranking_jogadores`

> O jogador que deu mais passes na partida foi **Enzo Fernández**, da Argentina, com um total de **94 passes**.

**Pergunta:** Qual jogador teve mais finalizações no primeiro tempo?

Ferramentas usadas: `ranking_jogadores`

> No primeiro tempo, houve um empate no número de finalizações. Os jogadores que mais finalizaram foram **Alexis MacAllister** e **Ángel Di María**, ambos da Argentina, com **2 finalizações** cada um.

**Pergunta:** Compare Messi e Mbappé

Ferramentas usadas: `comparar_jogadores`

> Aqui está a comparação estatística entre Lionel Messi e Kylian Mbappé na partida (incluindo prorrogação):
>
> * **Gols:** Mbappé marcou **3 gols**, enquanto Messi marcou **2 gols**.
> * **Finalizações (no gol):** Mbappé teve **6 finalizações (3 no gol)** contra **5 finalizações (4 no gol)** de Messi.
> * **xG (Gols Esperados):** Mbappé registrou **1.78 xG** e Messi **1.46 xG**.
> * **Passes:** Messi deu **60 passes** (49 certos, 81.7% de precisão) e Mbappé deu **27 passes** (19 certos, 70.4% de precisão).
> * **Dribles certos:** Mbappé completou **6 dribles**, enquanto Messi não registrou dribles certos.
> * **Desarmes:** Messi fez **2 desarmes** e Mbappé nenhum.
> * **Minutos jogados:** Ambos jogaram **141 minutos**.

**Pergunta:** E só na prorrogação?

Ferramentas usadas: `comparar_jogadores`

> Aqui está a comparação entre Lionel Messi e Kylian Mbappé apenas durante a **prorrogação** (período 6):
>
> * **Gols:** Ambos marcaram **1 gol** cada (xG de 0.51 para Messi e 0.81 para Mbappé).
> * **Finalizações (no gol):** Messi finalizou **2 vezes** (ambas no gol); Mbappé finalizou **2 vezes** (1 no gol).
> * **Passes e Criação:** Messi deu **11 passes** (9 certos, 81.8% de precisão) e **1 passe para finalização**. Mbappé deu **1 passe** (0 certos).
> * **Dribles certos:** Mbappé registrou **3 dribles certos**, enquanto Messi teve **0**.
> * **Desarmes e Recuperações:** Messi fez **1 desarme** e **1 recuperação**. Mbappé fez **0 desarmes** e **1 recuperação**.
> * **Faltas:** Messi cometeu **1 falta** e sofreu **0**; Mbappé não cometeu nem sofreu faltas.
> * **Minutos jogados:** Ambos jogaram os **35 minutos** da prorrogação.

**Pergunta:** Qual time aproveitou melhor as finalizações e quem mais finalizou por ele?

Ferramentas usadas: `visao_geral`, `ranking_jogadores`

> Analisando o aproveitamento das finalizações (considerando gols marcados no tempo normal e prorrogação):
>
> * **França** aproveitou melhor suas finalizações: marcou **3 gols com apenas 10 finalizações** (taxa de conversão de 30%).
> * **Argentina** marcou **3 gols com 20 finalizações** (taxa de conversão de 15%).
>
> O jogador que mais finalizou pela França foi **Kylian Mbappé**, com **6 finalizações**. Pela Argentina, o que mais finalizou foi **Lionel Messi**, com **5 finalizações**.

As respostas do modelo variam a cada execução.

### Interface

![Visão geral](docs/imagens/visao_geral.png)

![Filtros de eventos](docs/imagens/eventos.png)

![Perfil de jogador](docs/imagens/jogador.png)

![Comparação](docs/imagens/comparacao.png)

![Resumo e narração](docs/imagens/narracao.png)

![Agente ReAct](docs/imagens/agente.png)

## Documentação

- [API](docs/api.md)
- [Prompts e agente](docs/llm.md)
