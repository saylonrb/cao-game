# Caô!

Caô! é um projeto de jogo de cartas original para partidas privadas entre amigos no navegador. O projeto também serve como prática de Engenharia de Software, com descoberta de produto, requisitos verificáveis, decisões fundamentadas e desenvolvimento incremental.

**Situação:** Etapa 6 — base local I0 concluída; I1 (contas e lobby) é o próximo incremento. Ainda não há contas, salas ou partidas implementadas.

## Processo

1. Descoberta e visão do produto.
2. Engenharia de requisitos.
3. Viabilidade e pesquisa tecnológica.
4. Projeto e arquitetura.
5. Planejamento dos incrementos.
6. Desenvolvimento e testes.
7. Implantação, operação e evolução.

A passagem entre etapas depende de revisão e aprovação do responsável pelo produto. Publicação e outras ações externas exigem autorização específica.

## Ponto de retomada

- [Visão do produto](docs/00-visao/visao-produto.md)
- [Estado atual](docs/memoria/ESTADO_ATUAL.md)
- [Pendências](docs/memoria/PENDENCIAS.md)
- [Requisitos aprovados](docs/01-requisitos/requisitos.md)
- [Pesquisa de viabilidade técnica](docs/04-pesquisas/viabilidade-tecnica.md)
- [Decisões aprovadas](docs/memoria/DECISOES.md)
- [Arquitetura aprovada](docs/02-arquitetura/visao-arquitetural.md)
- [Roadmap proposto](docs/03-planejamento/roadmap.md)
- [Backlog inicial](docs/03-planejamento/backlog.md)

## Executar a base local

Pré-requisitos: Python 3.13 ou superior, [uv](https://docs.astral.sh/uv/), Node.js 24, npm e Docker com Compose. O `uv` pode instalar o Python automaticamente ao executar `uv sync --locked`. O banco ainda não é acessado pela API; o arquivo Compose prepara o PostgreSQL para o próximo incremento. Em Windows, o Docker Desktop precisa de um backend de virtualização, como [WSL 2](https://docs.docker.com/desktop/setup/install/windows-install/).

1. `docker compose up -d --wait postgres`
2. Em `backend/`: `uv sync --locked`; defina `DATABASE_URL` com a URL local do `.env.example` (no PowerShell: `$env:DATABASE_URL = 'postgresql://cao:cao@127.0.0.1:5432/cao'`) e execute `uv run --locked alembic upgrade head`.
3. Em `backend/`: `uv run --locked uvicorn cao_backend.app:app --reload --host 127.0.0.1 --port 8000`
4. Em `frontend/`: `npm ci` e `npm run dev`

A interface fica em `http://127.0.0.1:5173`. A rota de saúde da API fica em `http://127.0.0.1:8000/health`.

Verificações: em `backend/`, `uv run --locked ruff check .` e `uv run --locked pytest`; em `frontend/`, `npm run lint`, `npm test` e `npm run build`. O teste de migração aplica e reverte o esquema apenas quando `TEST_DATABASE_URL` aponta para um banco cujo nome termina em `_test`. Para executá-lo localmente, crie o banco uma vez com `docker compose exec -T postgres createdb -U cao cao_test` e, no PowerShell em `backend/`, defina `$env:TEST_DATABASE_URL = 'postgresql://cao:cao@127.0.0.1:5432/cao_test'` antes de `uv run --locked pytest`. O [workflow de CI](.github/workflows/ci.yml) fornece esse banco e repete as verificações em PRs para `staging` e `main`. Um push em `main` guarda o build da interface como artefato; nenhum deploy está configurado.

Documentos adicionais serão criados quando houver conteúdo real a registrar.
