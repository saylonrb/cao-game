# Decisões do projeto — Caô!

## D-002 — Base de migrações para I0

**Data:** 10/12/2026
**Status:** aprovada pelo responsável pelo produto em 10/12/2026, após revisão técnica do PR #5.

**Contexto:** o roadmap exige migração inicial que aplique e reverta em PostgreSQL de teste. O backend ainda não possui camada de persistência; a arquitetura prevê contas com apelido normalizado único, hash de senha e totais.

**Decisão técnica:** usar Alembic com SQLAlchemy e driver Psycopg 3. A URL do banco virá de `DATABASE_URL`, sem credenciais nos arquivos versionados. A primeira migração cria apenas `accounts`, com identificador UUID, apelido original e chave normalizada única, hash de senha e totais não negativos. Entidades de sessão, sala e partida serão migradas junto dos respectivos fluxos, quando seus detalhes forem definidos.

**Motivo:** uma migração pequena permite provar aplicação e reversão em banco real sem fixar prematuramente o modelo completo de salas e partidas. O driver explícito evita depender do padrão `psycopg2` de URLs `postgresql://` no SQLAlchemy 2.

**Limite:** esta escolha não define ainda política de sessão, limite de caracteres de apelido ou algoritmo de hash; esses detalhes pertencem a I1. A migração foi aplicada e revertida em PostgreSQL local e no CI antes da integração.

## D-001 — Stack da primeira versão

**Data:** 16/11/2026

**Status:** aprovada pelo responsável pelo produto.

**Contexto:** jogo privado em navegador, até dez pessoas por sala, desenvolvimento com orçamento inicial de R$ 0 e responsável com maior familiaridade em Python e Java.

**Alternativas estudadas:** Python + FastAPI + python-socketio; Java + Spring WebSocket/STOMP; TypeScript + Fastify/Socket.IO; Colyseus. Interface com React + Vite + TypeScript, SvelteKit ou Next.js. Persistência com PostgreSQL ou SQLite. Comparação e fontes em [viabilidade-tecnica.md](../04-pesquisas/viabilidade-tecnica.md).

**Decisão:** React + Vite + TypeScript para a interface; Python + FastAPI + python-socketio para o servidor; PostgreSQL para dados persistentes.

**Motivo:** Python aproveita a experiência do responsável e oferece um caminho documentado para HTTP e comunicação em tempo real. TypeScript ajuda a manter os modelos da interface claros. PostgreSQL oferece transações para contas, estatísticas e estado persistente.

**Consequências:** validar mensagens de rede em execução, manter contratos entre Python e TypeScript, testar reconexão e persistência de partidas. A escolha de provedor e plano de hospedagem continua aberta; Render Free + Neon Free é candidato, não serviço aprovado. A arquitetura ainda definirá bibliotecas auxiliares e a forma concreta de recuperação.
