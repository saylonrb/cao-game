# Estado atual — Caô!

**Atualizado em:** 10/12/2026

**Etapa:** 6 — desenvolvimento incremental; plano aprovado e base local I0 em andamento.

## Marco concluído

Visão do produto, requisitos, stack, arquitetura e plano de execução aprovados. ADR-0001 aceito. API e interface iniciais criadas; não há contas, salas ou partidas. A base foi publicada no repositório público `saylonrb/cao-game`, com `main` e `staging`. O primeiro CI revelou uma referência inválida à action `setup-uv`; a correção foi integrada por PRs #1 e #2. Os jobs Python e TypeScript passaram no CI final de `main`.

## Trabalho atual

I0 criou a API FastAPI + Socket.IO com rota `/health`, interface React/Vite/TypeScript de apresentação, lockfiles, Compose para PostgreSQL, testes de verificação e workflow de CI. Dependências locais instaladas e verificações de código executadas; `docker compose config` passou, mas o banco não pôde ser iniciado porque o daemon Docker não estava disponível. O CI executou no GitHub e passou após a correção. Render Free + Neon Free continuam apenas candidatos ao piloto.

Em 10/12/2026, as dependências foram reinstaladas a partir dos lockfiles. `uv` 0.13.13 instalou CPython 3.15.2 e os 30 pacotes do backend; `npm ci` instalou o frontend em Node.js 26.13.1/npm 11.20.0. Duas vulnerabilidades transitivas do npm (`cross-spawn` e `minimatch`) foram corrigidas apenas no `package-lock.json`; a auditoria posterior encontrou zero vulnerabilidades, inclusive após repetir `npm ci`. Ruff, pytest (1 teste), ESLint, Vitest (1 teste) e build passaram. Docker Desktop 4.102.0 e WSL 3.0.5 foram instalados, `docker compose config --quiet` passou e a Plataforma da Máquina Virtual foi habilitada. O Windows solicitou reinício (DISM código 3010). Em `chore/ambiente-i0`, foram adicionados Alembic, SQLAlchemy e Psycopg, a migração reversível inicial de `accounts`, testes de configuração e integração com PostgreSQL no CI. A migração compilou em modo SQL; o teste de banco foi pulado localmente, pois o daemon não iniciou. O PR #5 para `staging` está em rascunho; seu CI passou nos dois jobs, incluindo cinco testes Python com migração aplicada e revertida em PostgreSQL de teste. I0 permanece em andamento até prova local e revisão.

## Decisões recentes

- Salas privadas por código ou link têm até dez pessoas no total. Só o responsável atual inicia; após um minuto de desconexão, a função passa ao jogador conectado há mais tempo.
- O jogo usa contas por apelido e senha, estatísticas persistentes e um baralho inicial de 108 cartas. As regras de cartas, denúncia, reconexão, espectadores, vitória e nova partida estão detalhadas em [requisitos.md](../01-requisitos/requisitos.md).
- A primeira versão funciona em celular e computador, com um cenário e poucos avatares. O lançamento é para grupos pequenos de amigos; há um layout parcialmente pronto no Figma ainda não consultado.
- A validação inicial inclui telas de cerca de 360 px e 1280 px e três salas simultâneas de dez pessoas. Recuperação de senha e expulsão ficam para depois da primeira versão.
- O responsável conhece mais Python e Java e prefere custo inicial de R$ 0 enquanto possível. A stack aprovada consta em [DECISOES.md](DECISOES.md).
- O responsável aprovou a etapa 4, o ADR-0001 e o plano da etapa 5.
- O responsável aprovou o plano da etapa 5 e pediu testes unitários das funcionalidades e CI/CD. O workflow verifica código e testes em PRs e guarda o build da interface em `main`; deploy exige decisão posterior.

## Próxima tarefa

Após reiniciar o Windows, iniciar o daemon Docker e verificar PostgreSQL local, conexão e aplicação/reversão da migração. Revisar o PR #5 e D-002 antes de concluir I0. Depois iniciar I1 (contas e lobby) com testes unitários e de integração. O responsável autorizou commits, push de branches e abertura de PRs neste repositório em 16/11/2026. Antes de qualquer piloto remoto, validar reinícios, reconexão, cotas, backup e segurança.

## Referências

- [Visão do produto](../00-visao/visao-produto.md)
- [Pendências](PENDENCIAS.md)
- [Especificação de requisitos](../01-requisitos/requisitos.md)
- [Pesquisa de viabilidade técnica](../04-pesquisas/viabilidade-tecnica.md)
- [Decisões aprovadas](DECISOES.md)
- [Arquitetura aprovada](../02-arquitetura/visao-arquitetural.md)
- [Roadmap aprovado](../03-planejamento/roadmap.md)
- [Backlog inicial](../03-planejamento/backlog.md)
