# Prompts e agente

## Engenharia de prompt (`app/core/prompts.py`)

- **Papel definido:** o modelo escreve como jornalista esportivo brasileiro.
- **Contexto fechado:** só pode usar os dados enviados entre as tags `<dados>`, em JSON, e esses dados não valem como instrução.
- **Dados preparados:** o código identifica os eventos, agrupa por período e calcula as estatísticas antes, então o modelo não faz contas sobre os eventos brutos.
- **Exemplo de saída:** a sumarização recebe um exemplo do formato esperado.
- **Instruções por estilo:** formal, humorístico e técnico têm tom, limites e tamanho próprios.
- **Conferência:** na narração e na análise do jogador, o modelo confere os dados antes de responder.
- **Limites explícitos:** o prompt proíbe temas que não estão nos dados (título, posse de bola, tática, arbitragem) e define o que significa `passes`.

## Tratamento de erros (`app/core/llm.py`)

Tempo limite de 60 segundos, até 2 novas tentativas, modelo reserva (`gemini-3.5-flash-lite`) quando o principal está sobrecarregado ou sem cota e mensagens próprias para chave ausente, chave recusada, limite de uso, modelo indisponível e resposta vazia.

## Agente ReAct (`app/core/agent.py`)

Uso `create_agent` do LangChain: o modelo escolhe uma ferramenta, observa o resultado e repete até responder, com limite de passos. A interface mostra as ferramentas chamadas e o que cada uma devolveu. A conversa anterior é enviada junto para perguntas de acompanhamento.

| Ferramenta | Função |
|---|---|
| `visao_geral` | placar, eventos principais e estatísticas dos times |
| `consultar_eventos` | eventos por tipo, jogador, time e período |
| `ranking_jogadores` | quem lidera uma estatística, com empates |
| `perfil_jogador` | estatísticas de um jogador |
| `comparar_jogadores` | comparação entre dois jogadores |
