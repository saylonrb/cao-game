# I1 — Contas e lobby

**Estado em 10/12/2026:** implementado e testado localmente; PR #8 com CI verde, aguardando revisão antes da integração em `staging`. Esta entrega não inicia partidas.

## Critérios de aceitação

- Duas contas conseguem se cadastrar, entrar pelo mesmo convite e ver os participantes e as opções da sala.
- O total de pessoas é limitado a dez mesmo sob entradas simultâneas; a 11ª recebe `SALA_CHEIA`.
- Sessão ausente, revogada ou expirada impede acesso a perfil e sala.
- Apelidos equivalentes pela normalização não geram contas duplicadas; senha só é persistida como hash.
- Só o responsável altera opções; a elegibilidade de início exige dois jogadores, mas o início efetivo pertence a I3.
- Saída do responsável transfere a função ao jogador mais antigo; sala vazia é encerrada.

## Componentes e funções

| Parte | Tecnologia e arquivos | Função |
| --- | --- | --- |
| Interface | React, TypeScript, Vite; `frontend/src/App.tsx`, `style.css` | Cadastro e login, perfil com totais, criação e entrada por código/link, lista de participantes, nome e avatar, opções do responsável, saída. Consulta a sala a cada 3 segundos. |
| Cliente HTTP | `frontend/src/api.ts`; Fetch API | Tipos `Account`, `Room`, `RoomMember`; envia JSON com cookie de mesma origem e apresenta erros da API. O proxy de `frontend/vite.config.ts` encaminha `/api` ao FastAPI local. |
| API | FastAPI e Pydantic; `backend/cao_backend/app.py` | Valida corpos de requisição, origem das alterações, sessão e permissões; publica rotas de conta, sessão, perfil e sala. O ASGI do Socket.IO já existe, mas I1 ainda não emite eventos. |
| Regras | Python; `backend/cao_backend/domain.py` | Normaliza apelido, valida senha, nome, avatar e código; gera convite e verifica quem pode iniciar. |
| Segurança | Argon2id, `secrets`, SHA-256; `backend/cao_backend/security.py` | Hash e verificação de senha, token opaco aleatório, resumo do token no banco, limite local de tentativas por IP e rota. |
| Persistência | SQLAlchemy, Psycopg 3 e PostgreSQL; `backend/cao_backend/services.py` | Transações de cadastro, sessão, sala e participantes. Trava a linha da sala durante a entrada para preservar o limite de dez pessoas. |
| Esquema | Alembic; migrações `0001_accounts` e `0002_sessions_rooms` | `accounts` guarda apelido, hash e totais; `sessions` guarda resumo e prazo; `rooms` guarda código, fase, responsável e opções; `room_members` guarda lugar, papel, nome e avatar. |
| Verificações | pytest, HTTPX, Vitest, Testing Library, Ruff, ESLint, TypeScript | Regras puras, migrações, fluxos HTTP com PostgreSQL, concorrência de entrada, interações da interface e build. |

## Contrato HTTP

`POST /api/accounts` cria conta e sessão; `POST /api/sessions` entra; `DELETE /api/sessions/current` revoga a sessão; `GET /api/me` retorna o perfil. `POST /api/rooms` cria sala; `POST /api/rooms/{code}/members` entra; `GET /api/rooms/{code}` consulta; `GET /api/rooms/mine` lista salas da conta; `PATCH /api/rooms/{code}/me` altera nome e avatar; `PATCH /api/rooms/{code}/settings` altera opções; `DELETE /api/rooms/{code}/me` sai. `GET /api/rooms/{code}/start-check` verifica a elegibilidade, sem iniciar a partida.

## Regras de negócio e escolhas de I1

- Apelido tem 3–24 letras/números Unicode, `_` ou `-`. NFKC e `casefold` definem a chave única; a grafia escolhida continua visível.
- Senha tem 10–128 caracteres e é protegida por Argon2id. A sessão dura sete dias; o banco guarda SHA-256 do token, e o navegador recebe cookie `HttpOnly`, `SameSite=Strict`, com `Secure` em HTTPS.
- Alterações exigem `Origin` igual a `APP_ORIGIN` (padrão local `http://127.0.0.1:5173`). Há limites em memória por IP para cadastro, login e criação de sala. A política é uma proposta para revisão, registrada em D-003.
- Código de convite tem dez caracteres aleatórios. Código/link não dão acesso público aos dados: a conta precisa entrar na sala. Até dez pessoas, incluindo espectadores, são permitidas.
- Na fase `LOBBY`, a entrada cria um jogador. Em fases futuras, uma nova entrada é espectadora. Somente o responsável altera as opções. A consulta de elegibilidade exige fase `LOBBY` e ao menos dois jogadores.
- O perfil mostra `matches_played` e `wins`, criados em zero. A atualização desses totais depende do resultado transacional da partida em I3/I5.
- Nome e avatar são próprios da sala. Ao sair, o responsável passa ao jogador presente mais antigo. Se não restar jogador, a sala é encerrada.

## Limites e próximos incrementos

I1 forma o grupo, mas não executa jogo, turno, compra, ranking ou resultado. I2 implementará o motor de cartas isolado; I3 integrará início e partida em tempo real; I4 cuidará de reconexão e espectadores durante o jogo. A consulta do lobby por 3 segundos e os limites de tentativas em memória pressupõem uma instância local; comunicação em tempo real, proteção distribuída, backup e carga serão reavaliados antes do piloto remoto. O visual ainda precisa ser confrontado com o Figma e validado nos tamanhos e navegadores do I5.
