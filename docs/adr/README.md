# Decisões registradas (ADR)

| ADR | Decisão | Data |
|---|---|---|
| [0001](0001-opcoes-em-choices-py.md) | Opções moram no `choices.py` do app, em classes de escolhas do Django | 2026-12-04 |
| [0002](0002-mensagens-ao-usuario-por-toast.md) | Toda mensagem ao usuário sai pelo `django.contrib.messages` e aparece como toast | 2026-12-04 |
| [0003](0003-views-baseadas-em-classe.md) | Toda view é baseada em classe (CBV) | 2026-12-04 |
| [0004](0004-mascara-e-placeholder-nos-formularios.md) | Todo formulário tem placeholder, "Escolha..." nos selects e máscara nos campos com formato | 2026-12-04 |
| [0005](0005-imagem-antiga-apagada-ao-trocar.md) | A imagem antiga do produto sai do disco quando a foto é trocada, limpa ou o produto é apagado | 2026-12-04 |
| [0006](0006-modal-com-popover-sem-javascript.md) | O carrinho abre num modal feito com o atributo `popover` do HTML, sem JavaScript | 2026-12-09 |
| [0007](0007-usuario-customizado-no-app-contas.md) | O usuário do sistema é o `contas.Usuario` (AbstractUser com telefone, endereço e zona) e a área da Dona Lia exige `is_staff` | 2026-12-10 |
| [0008](0008-confirmacao-da-encomenda-so-para-quem-pode.md) | A confirmação da encomenda só abre para a equipe, o dono da conta ou quem a fez neste navegador (404 para o resto) | 2026-12-10 |
| [0009](0009-deploy-no-azure-com-postgresql.md) | O site vai para o Azure App Service com PostgreSQL, e o SQLite continua no computador | 2026-12-14 |
| [0010](0010-bolo-de-festa-no-carrinho-com-tamanho.md) | Bolo de festa pode ser guardado no carrinho com tamanho obrigatório | 2026-12-15 |
| [0011](0011-variaveis-azure-compativeis-com-roteiro.md) | Usar os nomes de variáveis do roteiro para configurar o Azure, mantendo aliases antigos | 2026-12-18 |
