# Estado atual — Caô!

**Atualizado em:** 10/12/2026

**Etapa:** 6 — desenvolvimento incremental; I0 e I1 integrados em `staging`, I2 em desenvolvimento.

## Marco concluído

Visão do produto, requisitos, stack, arquitetura e plano de execução aprovados. ADR-0001 aceito. API e interface iniciais criadas; não há contas, salas ou partidas. A base foi publicada no repositório público `saylonrb/cao-game`, com `main` e `staging`. O primeiro CI revelou uma referência inválida à action `setup-uv`; a correção foi integrada por PRs #1 e #2. Os jobs Python e TypeScript passaram no CI final de `main`.

## Trabalho atual

Na revisão técnica do PR #9, uma denúncia apagava indevidamente o anúncio de outro jogador. A correção preserva o anúncio de quem está no turno e limpa apenas o do infrator denunciado; um teste com três participantes cobre o caso. Ruff e 34 testes Python passaram localmente, e o CI do commit corrigido ficou verde. O parecer técnico foi registrado como revisão `COMMENT`, pois a conta autora não pode aprovar o próprio PR. A revisão automática rejeitou o merge por faltar aceite explícito do responsável para I2/D-004. O PR #9 permanece aberto e I3 não foi iniciado.

Em 10/12/2026, o responsável aprovou I1 e a política D-003 após a revisão técnica do PR #8. Uma correção restringiu a edição de nome/avatar à fase `LOBBY`, com teste de integração; os 12 testes Python e o CI do novo commit passaram. O PR #8 foi integrado em `staging` por squash. A branch `feat/motor-regras` partiu desse commit para I2. O motor em `game.py` implementa cartas, sorteio controlado, compra, efeitos, pilhas, anúncio, denúncia e conclusão sem API ou banco. Os testes das regras cobrem composição do baralho, turnos, compra, efeitos, pilhas, reposição, faltas de anúncio, vitória e empates. Ruff e os 33 testes Python passaram localmente; ESLint, quatro testes de interface e build também passaram. O PR #9 para `staging` foi aberto e os dois jobs de CI passaram; aguarda revisão. A decisão técnica reversível está em D-004 e a cobertura em [I2 — Motor de regras](../05-implementacao/i2-motor-regras.md). Nenhuma partida está integrada à interface.

Em 10/12/2026, a branch `feat/contas-lobby` implementou I1: cadastro/login e sessão persistida, perfil com totais, salas privadas com código/link, participantes, avatar/nome, opções do responsável, limite transacional de dez pessoas e sucessão do responsável ao sair. A migração `0002_sessions_rooms` foi aplicada ao PostgreSQL local. A interface usa o proxy `/api` e consulta periódica do lobby; Socket.IO ainda não transmite eventos. O navegador confirmou cadastro, criação de sala, alteração de opção e entrada de uma segunda conta por convite. A mensagem de elegibilidade do convidado foi corrigida após essa prova. Testes locais: Ruff passou; pytest com PostgreSQL de teste passou 12 testes; ESLint, Vitest (4 testes) e build passaram. O PR #8 para `staging` foi aberto, e os dois jobs do CI passaram. Esta implementação aguarda revisão do PR e da D-003; não há partida jogável, deploy ou validação de piloto. Componentes e regras estão em [I1 — Contas e lobby](../05-implementacao/i1-contas-lobby.md).

I0 criou a API FastAPI + Socket.IO com rota `/health`, interface React/Vite/TypeScript de apresentação, lockfiles, Compose para PostgreSQL, migração inicial, testes de verificação e workflow de CI. Render Free + Neon Free continuam apenas candidatos ao piloto.

Em 10/12/2026, as dependências foram reinstaladas a partir dos lockfiles. `uv` 0.13.13 instalou CPython 3.15.2 e os 30 pacotes do backend; `npm ci` instalou o frontend em Node.js 26.13.1/npm 11.20.0. Duas vulnerabilidades transitivas do npm (`cross-spawn` e `minimatch`) foram corrigidas apenas no `package-lock.json`; a auditoria posterior encontrou zero vulnerabilidades, inclusive após repetir `npm ci`. Ruff, pytest (1 teste), ESLint, Vitest (1 teste) e build passaram. Docker Desktop 4.102.0 e WSL 3.0.5 foram instalados e a Plataforma da Máquina Virtual foi habilitada. Em `chore/ambiente-i0`, foram adicionados Alembic, SQLAlchemy e Psycopg, a migração reversível inicial de `accounts`, testes de configuração e integração com PostgreSQL no CI. O PR #5 para `staging` passou nos dois jobs, incluindo cinco testes Python com migração aplicada e revertida em PostgreSQL de teste.

Após o reinício de 10/12/2026, o Docker Desktop iniciou e `postgres:17-alpine` ficou saudável. A conexão com `cao` respondeu em PostgreSQL 17.12; `alembic upgrade head` aplicou `0001_accounts`. Em `cao_test`, os cinco testes Python passaram localmente, incluindo aplicação e reversão; a tabela `accounts` não permaneceu no banco de teste. API `/health` respondeu `ok` por HTTP e a interface Vite respondeu HTTP 200. O responsável aprovou o encaminhamento após revisão técnica do PR #5 e da D-002 em 10/12/2026. O GitHub não aceita um evento `APPROVE` da própria conta autora; o parecer ficou registrado como revisão `COMMENT` no PR. O PR #5 foi integrado em `staging`, encerrando I0 com provas locais e no CI.

## Decisões recentes

- Salas privadas por código ou link têm até dez pessoas no total. Só o responsável atual inicia; após um minuto de desconexão, a função passa ao jogador conectado há mais tempo.
- O jogo usa contas por apelido e senha, estatísticas persistentes e um baralho inicial de 108 cartas. As regras de cartas, denúncia, reconexão, espectadores, vitória e nova partida estão detalhadas em [requisitos.md](../01-requisitos/requisitos.md).
- A primeira versão funciona em celular e computador, com um cenário e poucos avatares. O lançamento é para grupos pequenos de amigos; há um layout parcialmente pronto no Figma ainda não consultado.
- A validação inicial inclui telas de cerca de 360 px e 1280 px e três salas simultâneas de dez pessoas. Recuperação de senha e expulsão ficam para depois da primeira versão.
- O responsável conhece mais Python e Java e prefere custo inicial de R$ 0 enquanto possível. A stack aprovada consta em [DECISOES.md](DECISOES.md).
- O responsável aprovou a etapa 4, o ADR-0001 e o plano da etapa 5.
- O responsável aprovou o plano da etapa 5 e pediu testes unitários das funcionalidades e CI/CD. O workflow verifica código e testes em PRs e guarda o build da interface em `main`; deploy exige decisão posterior.

## Próxima tarefa

Obter aceite explícito do responsável para I2 e D-004 antes de integrar o PR #9 em `staging`. I3 integrará o motor ao lobby somente após esse gate. O responsável autorizou commits, push de branches e abertura de PRs neste repositório em 16/11/2026. Antes de qualquer piloto remoto, validar reinícios, reconexão, cotas, backup e segurança.

## Referências

- [Visão do produto](../00-visao/visao-produto.md)
- [Pendências](PENDENCIAS.md)
- [Especificação de requisitos](../01-requisitos/requisitos.md)
- [Pesquisa de viabilidade técnica](../04-pesquisas/viabilidade-tecnica.md)
- [Decisões aprovadas](DECISOES.md)
- [Arquitetura aprovada](../02-arquitetura/visao-arquitetural.md)
- [Roadmap aprovado](../03-planejamento/roadmap.md)
- [Backlog inicial](../03-planejamento/backlog.md)
