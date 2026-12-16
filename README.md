# Doce Lia · sistema (UC3 · Programador Web · Senac)

Projeto Django da Doce Lia, loja fictícia de doces artesanais. O projeto vem com:
- **Três apps:** `cardapio` (o `Produto` e a página do cardápio), `loja` (encomenda, carrinho, painel e as demais páginas) e `contas` (o `Usuario`, cadastro, login, Minha conta e logout).
- **Encomenda gravada no banco:** formulário com as regras de data, limite de bolos de festa e taxa de entrega, e a página de confirmação.
- **Área da Dona Lia** só para a equipe: o painel lista as encomendas do dia, muda o status e soma o total do dia.
- **Conta do cliente:** cadastro e login; quem entra já encontra a encomenda preenchida com seus dados.
- **Admin** para cadastrar produtos (com foto) e acompanhar as encomendas.
- **Design System** com toast nas mensagens e máscara nos campos de formulário.
- **Testes** (`python manage.py test`) e as regras do projeto no `CLAUDE.md` e em `docs/`.

---

## 1. Coloque o projeto no seu computador

Repositório da turma: **https://github.com/peri03bt/doce-lia-sistema**

Escolha um jeito de pegar o projeto:
- **Só baixar:** no repositório, botão verde **Code › Download ZIP**. Não precisa de conta no GitHub.
- **Clonar com o git:** `git clone https://github.com/peri03bt/doce-lia-sistema.git`
- **Ter a sua cópia no GitHub:** botão **Use this template › Create a new repository**, na sua conta. Você mexe à vontade na sua cópia; o repositório da turma não muda.

Dúvida ou erro no projeto: abra uma **Issue** no repositório. Conversa da turma (perguntas, mostrar o que fez): aba **Discussions**.

1. Extraia o `.zip` numa pasta sua (ex.: `Documentos\uc3`). Quem clonou já tem a pasta.
2. No VS Code: **Arquivo › Abrir Pasta** e escolha `doce-lia-sistema` (a pasta onde está o `manage.py`).
3. Abra um terminal **cmd** no VS Code (no `+` do terminal, escolha *Command Prompt*).

## 2. Confira o Python

```
py -0p
```

Precisa aparecer o **3.12, 3.13 ou 3.14** (recomendado: 3.14). O 3.15 ainda não funciona com o Django 5.2. Só tem 3.11 ou menos? Veja **Python antigo**, no fim.

## 3. Crie o ambiente e instale o Django

```
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python --version
pip install -r requirements.txt
```

Troque o `3.14` pela versão que apareceu no `py -0p`. No VS Code: `Ctrl+Shift+P` › **Python: Select Interpreter** › o que termina em `.venv\Scripts\python.exe`.

Crie o seu `.env` a partir do modelo e gere uma chave nova:

```
copy .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Cole a chave que apareceu no lugar de `troque-pela-chave-gerada`, dentro do `.env`. Sem ele, o Django para com `Falta DJANGO_SECRET_KEY`. O `.env` guarda segredo: nunca vai para o git nem para o zip.

## 4. Confira se tudo funciona

```
python manage.py check
python manage.py migrate
python manage.py runserver
```

O `check` diz `no issues (0 silenced)`; o `migrate` cria o `db.sqlite3` e aplica as migrações (o banco não vem no repositório: cada um gera o seu). Abra as páginas da tabela abaixo.

## 5. Crie o seu superusuário

O banco vem **sem nenhum usuário**. Com o servidor parado:

```
python manage.py createsuperuser
```

Usuário inventado, e-mail só Enter, senha inventada e guardada fora do código. Com ele você entra em **Entrar** (vai direto para o **Painel**) e no `/admin/`. Conta de cliente se cria pelo site, em **Criar conta**: ela não abre o painel.

### Já tinha o banco do Encontro 20? Troque o usuário sem perder as encomendas

No Encontro 21 o usuário do sistema passou a ser o `contas.Usuario` (`AUTH_USER_MODEL`, ver `docs/adr/0007-usuario-customizado-no-app-contas.md`). O Django não troca o usuário num banco que já foi migrado, então o banco é refeito uma vez. Com o servidor parado e **antes** de atualizar o código para o E21:

```
python manage.py dumpdata cardapio loja --indent 2 -o antes_e21.json
```

Depois de atualizar o código:

```
mv db.sqlite3 db.sqlite3.antes-e21        (Windows: ren db.sqlite3 db.sqlite3.antes-e21)
python manage.py migrate
python manage.py loaddata antes_e21.json
python manage.py createsuperuser
```

As encomendas e os produtos voltam; o superusuário é criado de novo. O `db.sqlite3.antes-e21` fica guardado até você conferir que está tudo lá.

---

## As páginas

| Endereço | Página | App | O que tem |
|---|---|---|---|
| `/` | Início | loja | Destaque, 3 produtos do cardápio e como encomendar |
| `/cardapio/` | Cardápio | cardapio | Um cartão por produto (`{% for %}`) e filtro por categoria (`?categoria=pote`, `?categoria=todos`); com o aceite dos cookies, abre na última categoria vista |
| `/encomenda/` | Encomenda | loja | Formulário (`EncomendaForm` e `ItemForm`) que confere as regras e grava a encomenda no banco |
| `/encomenda/<id>/ok/` | Confirmação | loja | Número, itens, taxa e total da encomenda gravada. Só abre para a equipe, o dono da conta ou quem fez a encomenda neste navegador; para o resto, 404 (`loja/acesso.py`) |
| `/carrinho/` | Carrinho | loja | Itens guardados na sessão (`loja/carrinho.py`), soma e o formulário que finaliza: confere a data de cada item e grava a encomenda numa transação. Nas outras páginas, o botão flutuante do canto inferior abre o carrinho num modal, com Finalizar compra apontando para cá |
| `/carrinho/adicionar/<id>/` | (sem página) | loja | Só POST: botão Adicionar ao carrinho do cardápio; bolo de festa exige escolher o tamanho, e cada tamanho fica em uma linha própria |
| `/carrinho/esvaziar/` | (sem página) | loja | Só POST: esvazia o carrinho da sessão |
| `/sobre/` | Sobre | loja | A história da Doce Lia (fictícia) |
| `/cookies/` | (sem página) | loja | Só POST: recebe Aceitar ou Recusar do aviso de cookies (`ResponderCookiesView`), grava `aviso_cookies` e volta para a página de origem; Recusar apaga as preferências (`loja/cookies.py`) |
| `/contas/cadastro/` | Criar conta | contas | Cadastro do cliente (`CadastroForm`): usuário, nome, e-mail, telefone, endereço, zona e senha duas vezes; já entra na conta |
| `/contas/login/` | Entrar | contas | Login do cliente e da equipe (`EntrarView`); sem `?next=`, a equipe vai para o painel e o cliente para o início |
| `/contas/minha-conta/` | Minha conta | contas | Pedidos em andamento, totais, avisos baseados no status atual e histórico; somente pedidos da conta autenticada |
| `/contas/logout/` | (sem página) | contas | Só POST: sai da conta (o carrinho sai junto) |
| `/painel/` | Painel | loja | Área da Dona Lia, só equipe (`is_staff`): pedidos mais solicitados hoje, histórico estimado de faturamento e entregas por região (filtro de 7, 30 ou 90 dias), além das encomendas do dia (`?data=2030-03-10`) e botões de status pela RN09 |
| `/painel/<id>/status/` | (sem página) | loja | Só POST: muda o status para o próximo ou cancelada (`PainelStatusView`) |
| `/design-system/` | Design System | loja | Cores, fontes, botões, cartões, formulário e tabela |
| `/admin/` | Admin | Django | Cadastro de produtos (com foto) e das encomendas |
| qualquer outro | 404 | — | Página de erro da Doce Lia (aparece só com `DEBUG = False`) |

## O Design System

Tudo o que dá a cara do site mora em `static/css/` e `static/js/`:

- **`tokens.css`:** as decisões de design: cores (`--cor-principal`, `--cor-destaque`...), fontes, espaços (`--esp-4`...), cantos (`--raio`) e sombras.
- **`ds.css`:** os componentes `.btn`, `.btn--secundario`, `.cartao`, `.selo`, `.alerta`, `.campo`, `.tabela`, `.grade`, `.filtros`.
- **`toast.css` e `js/toast.js`:** o aviso que aparece no canto da tela. Toda mensagem do sistema (encomenda enviada, login, erro) vira toast.
- **`js/mascaras.js`:** a máscara dos campos com formato, como o telefone `(11) 91234-5678`.

Para pôr a cara da sua agência, **não mexa no tokens.css nem no ds.css**: mude as variáveis ou cole o CSS da UC2 em **`static/css/estilo.css`**, que carrega depois e tem a palavra final. Veja tudo funcionando em `/design-system/`.

## O caminho de cada pedido

```
navegador → config/urls.py ─┬─ admin/        → admin do Django
                            ├─ contas/       → contas/urls.py   → contas/views.py   → cadastro, login e logout
                            ├─ cardapio/     → cardapio/urls.py → cardapio/views.py → cardapio/cardapio.html
                            └─ (o resto)     → loja/urls.py     → loja/views.py     → loja/*.html
todas as páginas: {% extends "base.html" %} → partials/_navbar.html + _footer.html + _carrinho_flutuante.html
```

## A pasta

```
doce-lia-sistema/
├── manage.py · requirements.txt · rodar_sql.py
├── README.md · COMANDOS-DJANGO.md · CLAUDE.md (regras do projeto)
├── docs/                  ← regras-de-negocio.md, deploy-e-ambientes.md (computador x Azure) e adr/ (decisões)
├── config/
│   ├── settings.py        ← apps contas, loja e cardapio, AUTH_USER_MODEL, templates, static, media, login, mensagens,
│   │                        banco (SQLite ou PostgreSQL), HTTPS e hosts pelas variáveis de ambiente
│   ├── urls.py            ← admin/, contas/, cardapio/, media/ (fotos) e o include da loja
│   └── tests.py           ← configuração de produção: fotos com DEBUG=False e página 500
├── contas/
│   ├── models.py          ← Usuario (AbstractUser + telefone, endereço, zona)
│   ├── forms.py · views.py · urls.py · mixins.py (SoEquipeMixin) · admin.py · tests.py
│   └── templates/contas/ (cadastro.html, minha_conta.html)
├── cardapio/
│   ├── models.py          ← Produto
│   ├── choices.py         ← Categoria
│   ├── admin.py · views.py · urls.py · signals.py · tests.py
│   ├── management/commands/limpar_imagens_orfas.py
│   └── templates/cardapio/cardapio.html
├── loja/
│   ├── models.py          ← Encomenda e ItemEncomenda
│   ├── choices.py         ← forma, zona, taxa, status e tamanho do bolo
│   ├── regras.py · conferir.py  ← as regras de negócio
│   ├── relatorios.py            ← estatísticas com dados das encomendas para o painel
│   ├── acesso.py          ← quem pode ver uma encomenda
│   ├── forms.py · formatos.py   ← formulários e a conferência do telefone
│   ├── carrinho.py · context_processors.py  ← carrinho na sessão e o carrinho em toda página
│   ├── admin.py · views.py · urls.py · tests.py
│   └── templates/loja/    ← inicio, encomenda, encomenda_ok, carrinho, sobre, painel, design_system
├── templates/
│   ├── base.html · 404.html · 500.html (erro do servidor, sem base.html)
│   ├── partials/_navbar.html · _footer.html · _carrinho_flutuante.html
│   ├── registration/login.html
│   └── admin/base_site.html
└── static/
    ├── css/tokens.css · ds.css · toast.css · estilo.css · admin.css
    ├── js/toast.js · mascaras.js
    └── img/logo.svg · pote.svg · festa.svg · sao_joao.svg
```

Não vêm no repositório: a pasta `.venv` e o `.env` (cada um cria os seus no passo 3), o `db.sqlite3` (o `migrate` cria), a pasta `media/` (as fotos que você cadastrar no admin) e a `staticfiles/` (o `collectstatic` cria, só para produção).

O `requirements.txt` também instala `gunicorn`, `psycopg` e `whitenoise`: são usados quando o site vai para o ar (Azure), e não atrapalham o `runserver`. O que muda entre o computador e o Azure está em `docs/deploy-e-ambientes.md`.

## Onde mora cada coisa

- **Produto:** é do cardápio, então mora em **`cardapio/models.py`**, e a tabela se chama **`cardapio_produto`** (app + model). Banco novo vem sem produtos: cadastre alguns no `/admin/` para o cardápio e a página inicial aparecerem cheios. Produto sem foto mostra o desenho da categoria.
- **Encomenda:** mora em **`loja/models.py`**, com os itens em `ItemEncomenda`. As regras (data mínima, limite de 6 bolos de festa por dia, taxa por zona) estão em `loja/regras.py` e `loja/conferir.py`, explicadas em `docs/regras-de-negocio.md`.
- **Opções** (categoria, forma, zona, status, tamanho): sempre no `choices.py` do app.

---

## Python antigo (3.11 ou menos)

O `manage.py` para com a mensagem *Este projeto precisa do Python 3.12 ou mais novo*. Para resolver:

1. Baixe o **Python 3.14** em `python.org/downloads/windows` (Windows installer 64-bit). Marque **Add python.exe to PATH**. Sem senha de administrador, desmarque *Use admin privileges*.
2. Feche e abra o terminal e confira com `py -0p`.
3. Apague o ambiente velho e refaça o passo 3: `rmdir /s /q .venv` e `py -3.14 -m venv .venv`.

Não dá para instalar nada no laboratório? Chame o professor.
