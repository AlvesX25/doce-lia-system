Estado: vigente · Atualizado: 2026-12-14 · Verificado contra: 547b807 (com o `.env`/python-dotenv ainda fora do commit)

# Bugs e sugestões de melhoria — Doce Lia

Levantamento feito pela leitura do código (não por teste automatizado novo). Cada item cita `arquivo::símbolo`.
Item resolvido: fica tachado no lugar, com `RESOLVIDO em DD/MM/AAAA` e o que mudou.

Gravidade: **Alta** (dado errado ou perda de dado) · **Média** (comportamento errado que o usuário percebe) · **Baixa** (borda, raro ou cosmético).

---

## 1. Bugs

### Alta

| # | Bug | Evidência | Sintoma | Direção |
|---|---|---|---|---|
| B1 | O total da encomenda usa o preço **atual** do produto, não o da hora da compra | `loja/models.py::ItemEncomenda.subtotal` lê `self.produto.preco`; `ItemEncomenda` não guarda preço | Dona Lia muda o preço no admin (`cardapio/admin.py::ProdutoAdmin.list_editable` deixa mudar direto na lista) e todas as encomendas antigas mudam de valor: confirmação, painel e "total do dia" (RF10) passam a mostrar outro valor | Campo `preco_unitario` em `ItemEncomenda`, gravado no momento da encomenda (`EncomendaView.post` e `Carrinho.finalizar`); `subtotal` passa a usar ele. Migration com valor atual para as linhas antigas |
| B2 | Encomenda de um item só não é gravada "tudo ou nada" | `loja/views.py::EncomendaView.post` faz `form.save()` e depois `ItemEncomenda.objects.create(...)` fora de transação (o carrinho usa `@transaction.atomic` em `Carrinho.finalizar`) | Se o item falhar ao gravar, fica no banco uma encomenda sem itens, com total = só a taxa, aparecendo no painel | Envolver as duas gravações em `transaction.atomic()` (mesmo padrão do carrinho) |

### Média

| # | Bug | Evidência | Sintoma | Direção |
|---|---|---|---|---|
| B3 | Cancelar no painel é um clique, sem volta | `loja/templates/loja/painel.html` (botão "Marcar como cancelada" igual aos outros) + `loja/regras.py::status_permitidos` (cancelada é fim do caminho) | Clique errado cancela a encomenda e não há como desfazer pelo site | Confirmação antes de cancelar (popover do DS, sem JS, como o modal do carrinho) e botão com estilo de perigo |
| B4 | A API do cardápio mostra produtos fora de venda | `cardapio/views.py::CardapioJsonView` usa `Produto.objects.all()` | `/cardapio/api/todos_produtos` lista produto marcado como "em falta" ou retirado, sem dizer que está indisponível | Filtrar `disponivel=True` ou incluir o campo `disponivel` no JSON (decisão do dono: a API é pública?) |
| B5 | Aviso de cookies desatualizado | `templates/base.html` (texto do `.aviso-cookies`) cita só o `csrftoken` | Desde o E20 o site usa também o `sessionid` (carrinho, login, encomendas feitas), e o aviso não fala dele. Fere a transparência que o próprio aviso promete (LGPD) | Citar o `sessionid` como cookie necessário (carrinho e login) |
| B6 | Produto que sai de venda some do carrinho sem aviso | `loja/carrinho.py::Carrinho.itens` descarta em silêncio produto apagado ou indisponível | Cliente adicionou 3 itens, finaliza e a encomenda sai com 2, sem nenhuma mensagem | Ao montar os itens, avisar por toast ("X saiu do cardápio e foi retirado do carrinho") e limpar a linha da sessão |
| B7 | Logado consegue criar outra conta e trocar de usuário | `contas/views.py::CadastroView` só barra o usuário logado no `get`; o `post` segue normal | Um POST para `/contas/cadastro/` com sessão aberta cria uma conta nova e faz login nela | Mesma checagem no `dispatch` (vale para GET e POST) |

### Baixa

| # | Bug | Evidência | Sintoma | Direção |
|---|---|---|---|---|
| B8 | Limite de 6 bolos de festa por dia (RN02) pode estourar | `loja/conferir.py::erros_de_data` conta e depois a view grava, sem trava | Dois clientes enviando ao mesmo tempo passam os dois na conta e o dia fica com 7+ | `select_for_update` ou nova conferência dentro da transação. Raro numa loja pequena |
| B9 | "Hoje" calculado de dois jeitos | `loja/conferir.py::erros_de_data` usa `date.today()`; `loja/views.py::PainelView` usa `timezone.localdate()` | No Linux o Django ajusta o fuso do processo e os dois batem; no Windows (máquina dos alunos) `date.today()` segue o relógio do sistema e pode divergir do `TIME_ZONE` | Usar `timezone.localdate()` nos dois |
| B10 | Data de entrega sem limite para frente | `loja/forms.py::EncomendaForm` e `loja/regras.py::data_valida` só conferem o mínimo | Aceita encomenda para 2099 | Limite máximo (ex.: 90 dias) como regra de negócio nova, com decisão do dono |
| B11 | E-mail repetido em contas diferentes | `contas/models.py::Usuario` herda `email` sem `unique`; `contas/forms.py::CadastroForm` não confere | Duas contas com o mesmo e-mail atrapalham uma futura recuperação de senha | `clean_email` que recusa e-mail já usado (o campo é opcional: só conferir quando vier preenchido) |
| B12 | Status muda pelo admin sem respeitar RN09 | `loja/admin.py::EncomendaAdmin` deixa editar `status` livre | Pelo admin, uma encomenda entregue volta para recebida | `readonly_fields = ("status",)` no admin, ou validação em `Encomenda.clean` |

---

## 2. Sugestões de melhoria — backend

| # | Sugestão | Onde | Por quê |
|---|---|---|---|
| M1 | Guardar preço no item (ver B1) e mostrar o histórico de preço | `loja/models.py::ItemEncomenda` | Valor da encomenda fica fiel ao que o cliente viu |
| M2 | Página "Minhas encomendas" para quem tem conta | nova `ListView` filtrando `request.user.encomendas` (o `related_name` já existe) | Hoje o cliente com conta só vê a encomenda pela confirmação logo após comprar |
| M3 | Limite de tentativas no login | `contas/views.py::EntrarView` | Com cadastro público, o login fica exposto a tentativa de senha em massa |
| ~~M4~~ | ~~Configuração de produção completa~~ | ~~`config/settings.py`~~ | ~~Falta `STATIC_ROOT`, `CSRF_TRUSTED_ORIGINS`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_*`~~ **RESOLVIDO em 14/12/2026**: `STATIC_ROOT`, WhiteNoise, PostgreSQL por `DBHOST` (e aliases `DJANGO_DB_*`), HTTPS por `DJANGO_HTTPS`, hosts com `WEBSITE_HOSTNAME`; `check --deploy` só com o W021 (ADRs 0009 e 0011, `docs/deploy-e-ambientes.md`) |
| M5 | Context processor só consulta o banco quando precisa | `loja/context_processors.py::carrinho` roda em toda página, inclusive no admin | Página do admin faz consulta do carrinho à toa |
| M6 | Confirmação com menos consultas | `loja/views.py::EncomendaOkView` | `get_queryset` com `prefetch_related("itens__produto")`, como o painel já faz |
| M7 | Destaques da página inicial escolhidos | `loja/views.py::InicioView` pega os 3 primeiros por categoria e nome | "Saindo do forno" mostra sempre os mesmos 3 por ordem alfabética; um campo `destaque` no `Produto` deixa a Dona Lia escolher |
| M8 | Filtro por status no painel | `loja/views.py::PainelView` | Dia cheio fica mais fácil ver só o que falta preparar |
| M9 | Remover código morto | `cardapio/models.py` (comentário `# Create your models here`), `cardapio/templates/cardapio/cardapio.html` (ramo `{% if not produto.disponivel %}` nunca roda: a view já filtra `disponivel=True`) | Menos coisa para o aluno ler sem propósito |
| ~~M10~~ | ~~`pip-audit` no venv e no checklist~~ | ~~`requirements.txt`~~ | ~~O pacote não estava instalado~~ **RESOLVIDO em 14/12/2026**: instalado no venv e no checklist de `docs/deploy-e-ambientes.md`. Achou 7 CVEs no Django 5.2.19 (corrigidas na 5.2.20): ver M11 |
| ~~M11~~ | ~~Atualizar o Django para 5.2.20~~ | ~~`requirements.txt`~~ | ~~`pip-audit` (14/12/2026): 7 CVEs no 5.2.19, entre elas injeção de SQL nos lookups `range`/`in` com alias e enumeração no changelist do admin~~ **RESOLVIDO em 14/12/2026**: `Django==5.2.20`; `pip-audit` sem achados, 94 testes OK no SQLite e no PostgreSQL 17 |

---

## 3. Sugestões de melhoria — frontend

| # | Sugestão | Onde | Por quê |
|---|---|---|---|
| F1 | Mudar quantidade e tirar um item do carrinho | `loja/templates/loja/carrinho.html`, `loja/carrinho.py::Carrinho` | Hoje só dá para esvaziar tudo; errou um item, perde o carrinho inteiro |
| F2 | Confirmação mostra o status atual | `loja/templates/loja/encomenda_ok.html` | A equipe abre a encomenda pelo painel e lê "Encomenda recebida!" mesmo quando ela já foi entregue ou cancelada |
| F3 | Tirar `style=""` dos templates | `templates/registration/login.html`, `contas/templates/contas/cadastro.html` (`margin: 0 auto`), `loja/templates/loja/inicio.html` (`padding-top:0`) | Regra do projeto: só tokens e classes do DS. Uma classe utilitária (`.centro`, `.secao--colada`) resolve |
| F4 | Fontes servidas pelo próprio site | `templates/base.html` (Google Fonts) | Cada visita manda o IP do cliente para o Google sem aviso (LGPD) e o site depende de rede externa |
| F5 | `<thead>` na tabela do carrinho e da confirmação | `loja/templates/loja/carrinho.html`, `loja/templates/loja/encomenda_ok.html` | Leitor de tela anuncia a coluna; o painel já faz certo |
| F6 | Estilo de perigo para ações sem volta | `static/css/ds.css` (`.btn--perigo`), painel e "Esvaziar o carrinho" | Cancelar e esvaziar parecem iguais a avançar |
| F7 | Data mínima no campo de data | `loja/forms.py::EncomendaForm` (`attrs={"min": ...}` com a data de amanhã) | O calendário já não oferece dia impossível; o servidor continua conferindo |
| F8 | Máscara do telefone sem pular o cursor | `static/js/mascaras.js::aplicar` | Corrigir um dígito no meio joga o cursor para o fim |
| F9 | Painel no celular | `loja/templates/loja/painel.html` | A tabela de 7 colunas não cabe em tela pequena; virar cartões abaixo de 720px, como o resto do DS |
| ~~F10~~ | ~~Página de erro 500 com a cara do site~~ **RESOLVIDO em 14/12/2026**: `templates/500.html`, sem `base.html`, com teste em `config/tests.py` | `templates/500.html` (o `404.html` já existe) | Com `DEBUG=False`, erro interno aparece na página crua padrão do Django; o 500 não pode estender `base.html` (o context processor do carrinho pode ser a causa do erro) |

---

## 4. O que foi conferido e está certo

- Confirmação da encomenda protegida contra troca de número na URL (`loja/acesso.py::pode_ver_encomenda`, ADR 0008).
- Painel só para a equipe (`contas/mixins.py::SoEquipeMixin`), mudança de status só por POST e só para o próximo passo (RN09).
- Redirect do aviso de cookies só para dentro do site (`loja/views.py::ResponderCookiesView`).
- Toast monta o texto com `textContent`, sem injetar HTML (`static/js/toast.js`).
- Segredos fora do código desde a mudança para `.env` (`config/settings.py`).
