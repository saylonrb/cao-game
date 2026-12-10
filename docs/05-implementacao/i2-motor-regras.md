# I2 — Motor de regras

**Estado em 10/12/2026:** implementado e testado no PR #9, com CI verde e revisão técnica registrada; aguarda aceite explícito do responsável para I2/D-004 antes da integração em `staging`. Motor isolado da rede e do banco.

## Critérios e cobertura

- Baralho inicial de 108 cartas, sete por jogador, primeira carta numérica e primeiro turno sorteado de forma reproduzível nos testes.
- Correspondência por cor, número ou símbolo; coringa e `+4` jogáveis em qualquer turno normal, com escolha explícita de cor.
- Compra comum somente sem carta jogável, uma carta por turno; pode jogar apenas a comprada ou passar. Compra não jogável passa a vez.
- Bloqueio, inversão (inclusive com dois jogadores), pilhas `+2`/`+4` e opção `+2` sobre `+4`; quem não responde compra toda a pilha e perde a vez.
- Anúncio antes da penúltima carta; primeira denúncia válida aplica uma carta, sem penalidade duplicada, até a próxima jogada do infrator.
- Conclusão espera a resolução da pilha; vencedor é o primeiro que permanece sem cartas, e os demais são classificados por quantidade com empates.
- Reposição recicla descartes preservando a carta da mesa e acrescenta novo conjunto quando necessário.

## Componentes e fluxo

`backend/cao_backend/game.py` contém `Card` e `Game`, o baralho `standard_deck`, `start_game`, consulta `playable` e ações `announce`, `play`, `draw`, `pass_after_draw`, `settle_stack`, `denounce`. Cada ação valida turno e regra antes de alterar o estado; falhas geram `AppError`. O motor recebe `random.Random` ou outro sorteador compatível nas operações que sorteiam. `backend/tests/test_game.py` cobre regras puras e sequências de ações sem servidor ou banco.

O estado registra mãos, monte, descartes, jogador da vez, sentido, cor ativa, pilha de compra, carta comprada no turno, anúncios, faltas, ordem de mãos zeradas e classificação. I3 adaptará essas ações a comandos HTTP/Socket.IO, persistência JSONB e projeções de mãos autorizadas. Nenhum endpoint de partida é criado em I2.

## Limites

O estado ainda não é salvo nem enviado a clientes. Idempotência, serialização, simultaneidade, reconexão, espectadores e totais persistidos pertencem à integração dos incrementos seguintes. As escolhas técnicas reversíveis estão registradas na D-004.
