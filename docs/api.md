# API

Execução: `python -m uvicorn app.api.main:app --reload`. A documentação interativa fica em `/docs`.

![Documentação interativa](imagens/api_docs.png)

## Endpoints

| Método e rota | Entrada | Saída |
|---|---|---|
| `POST /match_summary` | `match_id` (inteiro > 0) | placar, eventos principais e `sumarizacao` |
| `POST /player_profile` | `match_id`, `player_name` (2 a 80 caracteres), `include_analysis` (padrão `true`) | dados do jogador, `estatisticas`, `analise` e `aviso` |
| `POST /match_narration` | `match_id`, `style` (`formal`, `humoristico`, `tecnico`) | placar, `estilo` e `narracao` |

Os esquemas Pydantic de entrada e saída estão em `app/api/schemas.py`. Campos desconhecidos na entrada são recusados.

## Exemplos de uso

PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/match_summary -ContentType "application/json" -Body '{"match_id": 3869685}'
```

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/player_profile -ContentType "application/json" -Body '{"match_id": 3869685, "player_name": "Messi"}'
```

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/match_narration -ContentType "application/json" -Body '{"match_id": 3869685, "style": "tecnico"}'
```

## Erros

| Código | Quando acontece | Exemplo de resposta |
|---|---|---|
| 404 | Partida ou jogador não encontrado | `{"detail": "Partida 1 não encontrada no StatsBomb."}` |
| 409 | Nome que serve para mais de um jogador | `{"detail": "Mais de um jogador corresponde a 'Martinez': Damián Emiliano Martínez (Argentina), Lautaro Javier Martínez (Argentina)."}` |
| 422 | Entrada inválida (Pydantic) | `style` fora das três opções ou `match_id` negativo |
| 502 | Falha no StatsBomb ou no modelo | `{"detail": "Limite de uso do modelo atingido. Aguarde e tente de novo."}` |
| 503 | Sem chave do modelo | `{"detail": "Defina GOOGLE_API_KEY no ambiente ou no arquivo .env."}` |

Em `/player_profile`, se só o modelo falhar, as estatísticas são retornadas com `analise` nula e o motivo em `aviso`.
