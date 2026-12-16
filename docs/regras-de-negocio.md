# Regras de negócio da Doce Lia

Estado: vigente · Atualizado: 2026-12-15 · Verificado contra: código de 15/12/2026

Regras do kit da Doce Lia (loja fictícia de doces). Cada regra cita onde vive no código. **Código vence este doc** quando descreve comportamento; regra nova ou mudança de regra é decisão do dono do projeto (pergunte antes).

## Encomenda: data de entrega

| Regra | O que diz | Onde vive |
|---|---|---|
| RN01 | Nada é entregue no mesmo dia: o mínimo é 1 dia de antecedência | `loja/regras.py::dias_minimos`, `loja/regras.py::data_valida` |
| RN07 | Bolo de festa pede 3 dias de antecedência; em maio e junho, 5 | `loja/regras.py::dias_minimos` |
| RN03 | Doce de São João só é entregue em maio ou junho | `loja/regras.py::epoca_sao_joao`, `loja/conferir.py::erros_de_data` (usa `Produto.so_sao_joao`) |
| RN02 | No máximo 6 bolos de festa por data de entrega; encomenda cancelada não conta | `loja/regras.py::LIMITE_FESTA_POR_DIA`, `loja/regras.py::cabe_no_dia`, `loja/models.py::bolos_de_festa_no_dia` |

As quatro são conferidas juntas em `loja/conferir.py::data_aceita`, que marca o erro no campo da data do formulário.

## Encomenda: item e valores

| Regra | O que diz | Onde vive |
|---|---|---|
| RN04 | Bolo de festa só sai em 1; 1,5; 2 ou 3 kg, e o tamanho é obrigatório. Pode ser adicionado ao carrinho depois de escolher o tamanho; cada tamanho fica em uma linha separada | `loja/choices.py::TamanhoBolo`, `loja/forms.py::ItemForm.clean`, `loja/forms.py::AdicionarAoCarrinhoForm.clean`, `loja/carrinho.py::Carrinho` |
| RN06 | Retirada não paga taxa; entrega paga pela zona: R$ 6,00, R$ 8,00 ou R$ 10,00 | `loja/choices.py::TaxaEntrega`, `loja/choices.py::Zona.taxa`, `loja/regras.py::taxa_entrega` |
| RN10 | Total = soma dos itens (preço × quantidade, ou preço × kg × quantidade) + taxa | `loja/regras.py::preco_item`, `loja/regras.py::total_encomenda`, `loja/models.py::Encomenda.total` |
| — | Entrega exige zona e endereço; na retirada, os dois são apagados | `loja/forms.py::EncomendaForm.clean` |
| — | Quantidade de 1 a 50 por item e por tamanho no carrinho | `loja/forms.py::ItemForm`, `loja/forms.py::AdicionarAoCarrinhoForm`, `loja/carrinho.py::QUANTIDADE_MAXIMA` |
| — | Só produto disponível aparece no formulário e no cardápio | `loja/forms.py::ItemForm`, `cardapio/views.py::CardapioView` |

## Status da encomenda

Opções em `loja/choices.py::StatusEncomenda`.

| Regra | O que diz | Onde vive |
|---|---|---|
| RN09 | `recebida` (padrão) → `confirmada` → `pronta` → `entregue`, um passo por vez; `cancelada` pode acontecer antes de `entregue`. Entregue e cancelada são o fim do caminho | `loja/regras.py::PROXIMO_STATUS`, `loja/regras.py::status_permitidos`, `loja/models.py::Encomenda.proximos_status`, `loja/views.py::PainelStatusView` |
| RF10 | Total do dia: soma dos totais das encomendas de uma data de entrega, sem as canceladas | `loja/regras.py::total_do_dia`, `loja/views.py::PainelView` |

O status muda pelo painel (`/painel/`, só POST) e pelo admin. O admin não confere a RN09.

## Acesso

- Painel da Dona Lia (`/painel/`) e mudança de status só para conta da equipe (`is_staff`): sem login vai para o login; cliente logado volta para o início com aviso (`contas/mixins.py::SoEquipeMixin`). Decisão de 10/12/2026: com o cadastro aberto, só login deixaria qualquer cliente ver nome e telefone de todas as encomendas.
- Confirmação da encomenda (`/encomenda/<id>/ok/`) só para a equipe, o dono da conta ou quem fez a encomenda neste navegador (o número fica na sessão); para o resto, 404 (`loja/acesso.py::pode_ver_encomenda`, ADR 0008).
- Admin (`/admin/`) só para usuário da equipe (`is_staff`).

## Conta do cliente

| Regra | O que diz | Onde vive |
|---|---|---|
| — | Qualquer pessoa cria conta em `/contas/cadastro/`; nome e telefone obrigatórios, e-mail, endereço e zona opcionais. A conta criada pelo site nunca é da equipe | `contas/forms.py::CadastroForm`, `contas/views.py::CadastroView` |
| — | Comprar não exige conta. Quem está logado tem a encomenda ligada à conta e o formulário já vem com nome, telefone, endereço e zona dela | `loja/models.py::Encomenda.usuario`, `loja/views.py::dados_iniciais`, `loja/views.py::ligar_ao_cliente` |
| — | Apagar a conta não apaga as encomendas: o campo `usuario` fica vazio | `loja/models.py::Encomenda.usuario` (`SET_NULL`) |
| — | Login sem `?next=`: a equipe vai para o painel, o cliente para o início | `contas/views.py::EntrarView` |
| — | Minha conta exige login e mostra somente encomendas ligadas ao usuário. Recebidas, confirmadas e prontas ficam em andamento; entregues e canceladas ficam no histórico. A página mostra totais calculados, sem registrar pagamento, e avisos derivados do status atual, sem histórico de mensagens | `contas/views.py::MinhaContaView`, `contas/templates/contas/minha_conta.html` |
