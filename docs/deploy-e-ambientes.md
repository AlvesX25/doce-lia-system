Estado: vigente · Atualizado: 2026-12-18

# Deploy e ambientes — Doce Lia

O mesmo código roda em dois lugares. O que muda entre eles vem só das **variáveis de ambiente** (`.env` no computador; "Variáveis de ambiente" do App Service no Azure). Decisão e alternativas: `docs/adr/0009-deploy-no-azure-com-postgresql.md`.

## Os dois ambientes

| | Desenvolvimento (computador) | Produção (Azure App Service, Linux) |
|---|---|---|
| Servidor | `python manage.py runserver` | `gunicorn` (o App Service acha o `config/wsgi.py` sozinho) |
| Banco | SQLite (`db.sqlite3`), sem `DBHOST` nem `DJANGO_DB_HOST` | Azure Database for PostgreSQL (Flexible Server), com `DBHOST`, `DBNAME`, `DBUSER` e `DBPASS` |
| Static (CSS, JS, imagens do site) | `runserver` | WhiteNoise, depois do `collectstatic` (pasta `staticfiles/`) |
| Fotos dos produtos (`media/`) | pasta `media/` do projeto | `/home/media` (`DJANGO_MEDIA_ROOT`): a pasta `/home` sobrevive a um deploy novo |
| HTTPS | não há | certificado do `*.azurewebsites.net`, com `DJANGO_HTTPS=True` |
| `DEBUG` | `True` por padrão; deixe `DJANGO_DEBUG=True` | `DJANGO_DEBUG=False` |

## Variáveis de ambiente

Modelo comentado: `.env.example`. Todas são lidas em `config/settings.py`.

| Variável | Para que serve | Produção (Azure) |
|---|---|---|
| `DJANGO_SECRET_KEY` | chave que assina sessão, cookies e tokens; sem ela o projeto não sobe | chave nova, gerada só para produção |
| `DJANGO_DEBUG` | `True` mostra o erro detalhado; nunca em produção | `False` |
| `DJANGO_ALLOWED_HOSTS` | domínios que o site aceita | vazio (o `WEBSITE_HOSTNAME` entra sozinho) ou domínio próprio |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | origens `https://` aceitas no POST dos formulários | vazio (o `https://` + `WEBSITE_HOSTNAME` entra sozinho) |
| `WEBSITE_HOSTNAME` | criada **pelo Azure**, com o endereço do site | não preencher |
| `DJANGO_HTTPS` | liga redirecionamento para HTTPS e HSTS (1 hora) | `True` |
| `DBHOST` | vazio = SQLite; preenchido = PostgreSQL | `<servidor>.postgres.database.azure.com` |
| `DBNAME` / `DBUSER` / `DBPASS` | nome do banco, usuário e senha | os dados do servidor criado no Azure |
| `DBPORT` / `DBSSLMODE` | porta e criptografia da conexão | opcionais; `5432` e `require` são os padrões |
| `DJANGO_DB_*` | nomes antigos ainda aceitos para compatibilidade com `.env` existentes | não cadastrar na Azure se usar as variáveis acima |
| `DJANGO_MEDIA_ROOT` | pasta das fotos enviadas | `/home/media` |

`SESSION_COOKIE_SECURE` e `CSRF_COOKIE_SECURE` seguem `not DEBUG`: deixe `DEBUG=True` no computador e `False` na Azure.

## Peças de produção no código

| Peça | Onde | Por quê |
|---|---|---|
| `STATIC_ROOT` e `STORAGES` | `config/settings.py` | `collectstatic` junta o static de todos os apps (o admin incluído) em `staticfiles/`; WhiteNoise serve comprimido. Usa `CompressedStaticFilesStorage` (sem manifest) para os testes rodarem sem `collectstatic` |
| `WhiteNoiseMiddleware` | `config/settings.py::MIDDLEWARE`, logo depois do `SecurityMiddleware` | com `DEBUG=False` o Django não serve static |
| `SECURE_PROXY_SSL_HEADER` | `config/settings.py` | o HTTPS termina no proxy do Azure; sem isso o `SECURE_SSL_REDIRECT` entra em laço |
| rota `media/` com `django.views.static.serve` | `config/urls.py` | WhiteNoise não serve upload; numa loja pequena o Django dá conta (site grande: Azure Blob Storage) |
| `templates/500.html` | sem `extends "base.html"` | o erro pode vir do banco ou do context processor do carrinho, que o `base.html` usa |
| testes | `config/tests.py` | media com `DEBUG=False` e página 500 |

## Conferir antes de publicar

```bash
python manage.py test                                    # OK
python manage.py makemigrations --check --dry-run       # No changes detected
# com as variáveis de produção no terminal (DJANGO_DEBUG=False, DJANGO_HTTPS=True, WEBSITE_HOSTNAME=...):
python manage.py check --deploy    # sobra só o W021 (preload do HSTS), de propósito: endereço temporário
python manage.py collectstatic --noinput
pip-audit -r requirements.txt
```

Testado em 2026-12-14: 94 testes OK no SQLite e no PostgreSQL 17 (Docker), com Django 5.2.20, `collectstatic` com 138 arquivos e `check --deploy` com 1 aviso (W021).

## Pontos de atenção

- **Trocar SQLite por PostgreSQL não leva os dados.** O banco novo começa vazio: `migrate`, `createsuperuser` e os produtos de novo pelo admin (ou `dumpdata`/`loaddata`, só com dados fictícios).
- **`DJANGO_HTTPS=True` no computador** manda o `runserver` para `https://`, que ele não tem. Localmente, deixe `False`.
- **`DJANGO_DEBUG=False` no computador** marca os cookies como seguros; use `True` no desenvolvimento local sem HTTPS.
- **Plano gratuito tem prazo.** O crédito do teste do Azure acaba; desligar ou excluir o grupo de recursos no fim evita cobrança.
- **`gunicorn` não roda no Windows.** Ele só é usado no Azure (Linux); no computador continua o `runserver`.
