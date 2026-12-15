# CLAUDE.md

Guia para o Claude Code (e para quem programa) neste repositório.

**Doce Lia** é o sistema de uma loja fictícia de doces artesanais: site com cardápio, encomenda gravada no banco, conta do cliente, área da Dona Lia (só equipe) e admin. Projeto didático da UC3 (Programador Web, Senac): código claro, em português, no padrão de mercado.

Pilha: Python 3.12 a 3.14 · Django 5.2.20 · SQLite (`db.sqlite3`) no computador e PostgreSQL (`psycopg`) no Azure · Pillow · WhiteNoise e gunicorn em produção · CSS próprio sem framework (Design System em `static/css/`) · JavaScript só no toast (`static/js/toast.js`) e nas máscaras dos formulários (`static/js/mascaras.js`).

## Comandos

```bash
# Ambiente (Linux/macOS: source .venv/bin/activate · Windows cmd: .venv\Scripts\activate.bat)
python -m venv .venv
pip install -r requirements.txt

python manage.py check                          # o certo é "no issues (0 silenced)"
python manage.py runserver                      # http://127.0.0.1:8000/
python manage.py makemigrations                 # depois de mudar um model
python manage.py makemigrations --check --dry-run   # confere que nenhum model ficou sem migração
python manage.py migrate
python manage.py test                           # loja, cardapio e contas
python manage.py test loja.tests.EncomendaTest  # uma classe de teste
python manage.py createsuperuser
python manage.py limpar_imagens_orfas         # lista imagens de produto sem uso; --apagar apaga
```

Lista comentada de todos os comandos: `COMANDOS-DJANGO.md`.

## Documentação, e quando ler cada uma

| Doc | Ler quando | Escopo |
|---|---|---|
| `README.md` | subir o projeto do zero | instalação, páginas, pastas, caminho de cada pedido |
| `COMANDOS-DJANGO.md` | não lembrar o que um comando faz | terminal, venv, pip, manage.py |
| `BUGS_E_MELHORIAS.md` | antes de corrigir um bug ou escolher a próxima melhoria | bugs conhecidos por gravidade e sugestões de backend e frontend, com arquivo e símbolo |
| `docs/regras-de-negocio.md` | antes de mexer em encomenda, data, taxa, tamanho ou status | RN01 a RN10, RF10, acesso e conta do cliente, e onde cada regra vive no código |
| `docs/deploy-e-ambientes.md` | antes de mexer em `settings.py`, variável de ambiente ou publicar no Azure | desenvolvimento x produção, cada variável, peças de produção, conferência antes de publicar |
| `docs/adr/README.md` | antes de reverter uma decisão que parece estranha | opções em `choices.py`, mensagens por toast, views em classe, máscara e placeholder, imagem antiga apagada, modal com popover sem JavaScript, usuário customizado (`contas.Usuario`), painel só para equipe, confirmação da encomenda protegida e deploy no Azure com PostgreSQL |
| `.claude/skills/limpar-codigo-morto/` (`/limpar-codigo-morto`) | antes de apagar código, template, CSS ou pacote que parece sem uso | levantamento por script, auditoria pelo agent `auditor-de-codigo-morto`, limpeza por lote aprovado |
| `/design-system/` (no navegador) | antes de criar ou mudar template ou CSS | cores, fontes, botões, cartões, alertas, toast, botão flutuante e modal, formulário, tabela |

## Arquitetura

```
config/       settings.py (AUTH_USER_MODEL = contas.Usuario; banco, HTTPS e hosts pelas variáveis de ambiente) · urls.py (admin/, contas/, cardapio/, media/, o resto vai para a loja) · tests.py (media e página 500)
contas/       Usuario (AbstractUser + telefone, endereço, zona), CadastroForm, CadastroView, EntrarView, SairView
  mixins.py     SoEquipeMixin: página da equipe (is_staff); sem login vai ao login, cliente volta ao início
loja/         encomenda e páginas da loja
  choices.py    Forma, Zona, TaxaEntrega, StatusEncomenda, TamanhoBolo
  regras.py     regras puras, sem banco (RN01, RN02, RN03, RN06, RN07, RN09, RN10, RF10)
  conferir.py   regras que dependem do produto e do banco (data_aceita, data_aceita_para_itens)
  acesso.py     quem pode ver uma encomenda (equipe, dono da conta, quem a fez nesta sessão); página que mostra encomenda usa pode_ver_encomenda
  models.py     Encomenda (FK usuario opcional, SET_NULL), ItemEncomenda (FK Produto com PROTECT), bolos_de_festa_no_dia
  forms.py      EncomendaForm (ModelForm) e ItemForm (Form), com placeholder e máscara nos widgets
  formatos.py   conferência no servidor dos campos com máscara (formatar_telefone)
  carrinho.py   Carrinho na sessão (só id e quantidade; bolo de festa não entra) e finalizar com transaction.atomic
  context_processors.py  carrinho (itens, soma, quantidade) em toda página, para o botão flutuante
  cookies.py    aviso e preferências em cookie (zona, forma, produto, tamanho, categoria): só com o aceite, valor sempre conferido, nada de dado pessoal
  views.py      todas as views da loja, inclusive PainelView e PainelStatusView (área da Dona Lia)
cardapio/     Produto (models.py), Categoria (choices.py), página e JSON (views.py)
  signals.py    apaga do disco a imagem trocada ou do produto apagado; limpar_imagens_orfas (management/commands) para as antigas
templates/    base.html, partials/ (_navbar, _footer, _carrinho_flutuante: botão no canto superior e modal), registration/login.html, admin/base_site.html, 404.html, 500.html (sem base.html)
static/css/   tokens.css (decisões de design) → ds.css (componentes) e toast.css → estilo.css (personalização, carrega por último); admin.css
static/js/    toast.js · mascaras.js (telefone, cep, cpf, cnpj), os dois carregados no base.html
docs/         regras-de-negocio.md, deploy-e-ambientes.md, adr/
.claude/      skills/limpar-codigo-morto (script e critérios) · agents/auditor-de-codigo-morto.md
```

Caminho de um pedido: `config/urls.py` → `<app>/urls.py` → classe em `<app>/views.py` → template que estende `base.html`.

## Regras obrigatórias

### Toda view é baseada em classe (CBV)
Nada de `def view(request)`. Escolha a classe genérica do Django pela tarefa: `TemplateView` (página), `ListView` (lista), `DetailView` (um objeto, com 404), `TemplateView` com `get`/`post` (formulários com regra extra), `View` (JSON), `LoginView`/`LogoutView` (acesso). Login exigido: `LoginRequiredMixin` primeiro na herança. Página da equipe: `SoEquipeMixin` (de `contas/mixins.py`), nunca só login, porque qualquer pessoa cria conta. Usuário no código: `get_user_model()` ou `settings.AUTH_USER_MODEL`, nunca `auth.models.User`. Nome: assunto + `View`; a rota usa `.as_view()`. Tabela com exemplos reais: `docs/adr/0003-views-baseadas-em-classe.md`.

### View fina, regra fora dela
A view recebe o pedido, chama o formulário e a regra e devolve a resposta. Regra de negócio pura vai em `regras.py` (sem banco, testável sem servidor; o "hoje" é parâmetro); regra que consulta o banco vai em `conferir.py` ou num método/função do `models.py`. Validação de campo e entre campos fica no `clean()` do formulário.

### Opções no `choices.py`, em classe do Django
Toda lista de opções (forma, zona, status, taxa, tamanho, categoria) mora em `<app>/choices.py`, como `TextChoices`, `IntegerChoices` ou `class X(Decimal, models.Choices)`. Nunca constante solta (lista, tupla, dicionário) nem comparação com texto solto: use o membro (`Categoria.FESTA`). Ver `docs/adr/0001-opcoes-em-choices-py.md`.

### Mensagem ao usuário só pelo `messages`, e ela vira toast
Todo resultado para o usuário (sucesso, erro, aviso, info) é `messages.<nível>(request, "...")` na view. Nunca aviso de resultado escrito no template. O `toast.js` mostra cada mensagem no site e no admin; em JavaScript da página, `toast.sucesso("...")`. `.alerta` fixo só para conteúdo da página. Ver `docs/adr/0002-mensagens-ao-usuario-por-toast.md`.

### Formulário: placeholder em todo campo e máscara em todo campo com formato
Todo formulário fica em `forms.py` (nada de `<input>` solto no template, exceto o login do Django) e todo campo recebe, no widget:
- **placeholder** em todo campo de digitação, com exemplo fictício no formato esperado (`"Ex.: Maria da Silva"`, `"(11) 91234-5678"`);
- **primeira opção "Escolha..."** em todo select (`empty_label="Escolha o produto"` ou `choices = [("", "Escolha a zona")] + Zona.choices`), nunca `---------`;
- **máscara** em todo campo com formato (telefone, CEP, CPF, CNPJ): `attrs={"data-mascara": "telefone", "inputmode": "tel", "maxlength": "15"}`. O `static/js/mascaras.js` aplica sozinho, em qualquer página;
- **conferência no servidor** de todo campo com máscara (`clean_<campo>` chamando `loja/formatos.py`), porque o JavaScript pode estar desligado;
- `autocomplete` quando existir (`name`, `tel`, `street-address`, `postal-code`).

Máscara nova: função em `MASCARAS` no `mascaras.js` e a irmã dela no `formatos.py`, com teste e exemplo em `/design-system/`. Data usa `type="date"` (o navegador já mascara). `loja/tests.py::FormulariosPadraoTest` falha se um campo ficar sem placeholder ou um select sem "Escolha...": formulário novo entra na lista `FORMULARIOS`. Ver `docs/adr/0004-mascara-e-placeholder-nos-formularios.md`.

### Design System: só tokens, e a vitrine junto
Cor, fonte, espaço, raio e sombra vêm das variáveis de `static/css/tokens.css` (`--cor-*`, `--fonte-*`, `--esp-*`, `--raio`, `--sombra*`). Valor solto no CSS é proibido; precisou de um valor novo, crie o token. Componente novo entra em `ds.css` (ou arquivo próprio importado por ele, como o `toast.css`) e ganha exemplo em `loja/templates/loja/design_system.html` no mesmo trabalho. `estilo.css` é só para personalizar por cima do DS. Formulário do Django (`{{ form.as_p }}`) já tem estilo em `estilo.css`.

### Reutilizar antes de criar
Antes de criar função, classe CSS, template ou partial, procure (Grep) em `loja/`, `cardapio/`, `templates/` e `static/`. Regra que já existe em `regras.py` não é reescrita na view nem no template.

### Nomes em português que revelam a intenção
Código, nomes e comentários em português, no vocabulário do negócio (encomenda, item, zona, taxa, bolo de festa). Comentário explica o porquê, não repete o código. Função faz uma coisa só: se o nome pede "e", separe.

### Model mudou, migração junto
Mudou `models.py` → `makemigrations`, confira o SQL com `sqlmigrate` e aplique com `migrate`. Nunca editar migração já aplicada. Antes de encerrar, `makemigrations --check --dry-run` diz "No changes detected".

### Teste junto com a mudança
View, regra ou formulário novo vem com teste em `<app>/tests.py` (`django.test.TestCase`, `reverse()` pelo nome da rota). Mudou comportamento: rode `python manage.py test` e só entregue com tudo `OK`. Regra de `regras.py` se testa sem banco.

### Só dados fictícios
Teste, exemplo, fixture e banco de desenvolvimento usam dados inventados: "Cliente Teste", telefone de zeros, "Rua Exemplo, 100". Nunca nome, telefone, endereço ou foto de pessoa real. `db.sqlite3`, `media/` e `.venv/` não vão para o git nem para zip de entrega.

### Segredo fora do código
Senha, token e chave nunca no código, no git ou em mensagem. `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, banco e HTTPS vêm do `.env` (lido pelo `python-dotenv` no `settings.py`; no Azure, das variáveis de ambiente do App Service); o modelo versionado é o `.env.example`, só com valor de exemplo. Variável nova: entra no `.env.example` no mesmo commit.

### Dependência com versão fixa
Pacote novo só se a biblioteca padrão e o Django não resolvem. Antes: pesquise a versão estável atual, fixe com `==` no `requirements.txt` e confira vulnerabilidade (`pip-audit`).

### Doc muda junto com o código
Mudou uma regra de negócio: atualize `docs/regras-de-negocio.md` no mesmo trabalho (regra nova ou alterada é decisão do dono: pergunte antes). Decisão que alguém poderia querer reverter sem saber o motivo vira ADR em `docs/adr/` (`NNNN-slug.md`, linha no `docs/adr/README.md`). Página, rota ou pasta nova: atualize as tabelas do `README.md`.

## Git e commits

- **Nunca** fazer `git commit`, `git push` ou `--amend` sem o pedido explícito do dono.
- **Nunca** adicionar `Co-Authored-By: Claude`, nem qualquer linha que mencione Claude, Anthropic ou IA, na mensagem do commit ou do pull request.
- Mensagem só com o conteúdo da mudança, no imperativo, assunto com até 50 caracteres (`feat: adiciona toast`, `fix: corrige taxa da zona 3`); corpo só quando o porquê não é óbvio.
- A descrição do commit inclui data e hora de Brasília, no formato `DD/MM/AAAA HH:MM` (`TZ='America/Sao_Paulo' date '+%d/%m/%Y %H:%M'`).
- Antes do commit: `check`, `test` e `makemigrations --check` sem erro.
