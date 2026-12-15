# ADR 0009 — O site vai para o Azure App Service com PostgreSQL, e o SQLite continua no computador

Data: 2026-12-14 · Status: aceito · Commits/Branch: main

## 1. Contexto
A Doce Lia só rodava no `runserver`, com SQLite e `DEBUG=True`. Para publicar, faltava `STATIC_ROOT`, servidor de produção, cookies seguros, origens confiáveis do CSRF e página 500 (`BUGS_E_MELHORIAS.md`, M4 e F10). O `static()` do `config/urls.py` deixa de servir as fotos quando `DEBUG=False`. A hospedagem precisa rodar Python.

## 2. Decisão
- Hospedagem: **Azure App Service (Linux, Python)**, com **Azure Database for PostgreSQL (Flexible Server)**.
- O banco é escolhido pela variável `DJANGO_DB_HOST`: vazia, SQLite; preenchida, PostgreSQL (`psycopg`). Variáveis separadas (`DJANGO_DB_*`) e não uma URL única, para não depender de pacote (`dj-database-url`) e para cada parte da conexão ficar à vista.
- Static pelo **WhiteNoise**; servidor **gunicorn**, o padrão do App Service.
- HTTPS ligado por `DJANGO_HTTPS`, separado do `DEBUG`, para `DEBUG=False` continuar rodando no computador sem certificado. HSTS de 1 hora e sem preload, porque o endereço `*.azurewebsites.net` é temporário.
- Fotos no disco do App Service (`/home/media`), servidas pelo Django (`django.views.static.serve`).

## 3. Alternativas descartadas
- **PythonAnywhere com SQLite**: quase nada muda no código e não pede cartão, mas não mostra banco separado nem a configuração por variáveis do App Service, que é o padrão de mercado buscado.
- **Render ou Railway**: disco apagado a cada deploy (fotos e SQLite somem), banco gratuito com prazo curto ou crédito pequeno.
- **`dj-database-url` com `DATABASE_URL`**: uma variável só, mas mais um pacote e a conexão escondida numa string.
- **Azure Blob Storage para as fotos (`django-storages`)**: o certo para site grande, mas é mais um serviço, uma chave e um pacote para uma loja pequena.
- **`CompressedManifestStaticFilesStorage`**: troca o nome dos arquivos para cache longo, mas os testes (que rodam com `DEBUG=False`) e a página 500 quebram sem `collectstatic`.

## 4. Consequências
- Três pacotes novos no `requirements.txt` (`gunicorn`, `psycopg[binary]`, `whitenoise`), com versão fixa.
- Os dados do SQLite não vão sozinhos para o PostgreSQL: o banco de produção começa vazio.
- Servir fotos pelo Django gasta o processo do site; se a loja crescer, as fotos vão para o Blob Storage.
- `check --deploy` termina com 1 aviso, o W021 (preload), de propósito.
- Passo a passo e variáveis: `docs/deploy-e-ambientes.md`.

## 5. Verificação
2026-12-14: 94 testes OK no SQLite e 93 no PostgreSQL 17 (Docker; o 94º, do `DJANGO_MEDIA_ROOT` vazio, veio depois); `collectstatic` copia 138 arquivos; `check --deploy` com as variáveis de produção mostra só o W021.
