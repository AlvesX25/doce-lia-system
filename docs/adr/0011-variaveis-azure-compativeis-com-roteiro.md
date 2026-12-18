# ADR 0011 — Usar os nomes de variáveis do roteiro para configurar o Azure

Data: 2026-12-18 · Status: aceito

## Contexto

O roteiro didático de preparação para o Azure cadastra `DBHOST`, `DBNAME`,
`DBUSER` e `DBPASS`. A configuração anterior usava somente nomes `DJANGO_DB_*`,
diferentes dos apresentados no passo a passo.

## Decisão

- Usar `DBHOST`, `DBNAME`, `DBUSER` e `DBPASS` como nomes principais no Azure.
- Manter os nomes `DJANGO_DB_*` como aliases de compatibilidade para arquivos
  `.env` já existentes.
- Usar `DEBUG=True` como padrão local e exigir `DJANGO_DEBUG=False` na Azure.
- Marcar os cookies como seguros quando `DEBUG=False`, como no roteiro; o
  redirecionamento HTTPS e o HSTS continuam controlados por `DJANGO_HTTPS`.
- Manter a chave secreta obrigatória no ambiente, sem fallback inseguro no código.

Esta decisão atualiza somente os nomes e padrões ambientais do ADR 0009; Azure
App Service, PostgreSQL, SQLite local e WhiteNoise permanecem inalterados.
