# Pendências — Caô!

**Ponto de controle atual:** Etapa 6 autorizada; I0 parcialmente verificado em 10/12/2026. Hospedagem remota ainda não foi escolhida.

## Decisões e provas pendentes

1. Reiniciar o Windows para aplicar a Plataforma da Máquina Virtual habilitada em 10/12/2026 (DISM código 3010), iniciar o daemon Docker Desktop e então iniciar PostgreSQL local, verificar conexão e aplicar/reverter a migração inicial de `accounts` em banco de teste. `docker compose config --quiet` passou; a migração compilou sem conexão, mas a execução local ainda não foi testada.
2. Revisar o PR #5 e D-002 antes de marcar a base como concluída. O CI passou em 10/12/2026 com PostgreSQL de teste e cinco testes Python, incluindo aplicação e reversão da migração.
3. Implementar I1 (contas e lobby) com testes unitários e de integração; o CI remoto da base anterior passou após a correção por PRs #1 e #2.
4. Definir navegadores suportados e metas de resposta após medição; detalhar sessão, backup e monitoramento antes do piloto remoto.
5. Avaliar Render Free + Neon Free e alternativas apenas quando houver necessidade de piloto remoto; não criar serviços ou aceitar despesas sem autorização.
6. Na implementação, provar reconexão, recuperação após reinício, cotas de hospedagem, proteção de contas e mãos ocultas; consultar o layout parcialmente pronto no Figma quando o projeto da interface começar.

## Para detalhamento posterior

- Definir nomes e aparência das cartas, conjunto inicial de avatares e cenário.
- Planejar recuperação de senha, histórico detalhado de partidas, expulsão de participantes e novas opções visuais como possibilidades futuras, fora da primeira versão.
- Avaliar proteção contra abuso de convites e de criação de salas durante o projeto de segurança.

Os requisitos e critérios de aceitação da primeira versão estão em [requisitos.md](../01-requisitos/requisitos.md).
