# ADR 0006 — O carrinho abre num modal feito com o atributo popover do HTML, sem JavaScript

Data: 2026-12-09 · Status: aceito · Atualizado: 2026-12-15 · Commits/Branch: main

## 1. Contexto
O dono pediu o carrinho como botão flutuante no canto inferior direito, com espaço próprio para o ícone, abrindo um modal com o botão Finalizar compra que leva para `/carrinho/`. O projeto usa JavaScript só no toast e nas máscaras (`CLAUDE.md`), e o modal precisa dos itens da sessão em toda página.

## 2. Decisão
- O modal é um `<div popover>` e o botão aponta para ele com `popovertarget` (`templates/partials/_carrinho_flutuante.html`). O navegador abre, fecha com Esc ou clique fora e põe o modal na camada de cima, sem nenhuma linha de JavaScript.
- O botão fica fixo no canto inferior direito; `.btn-flutuante__icone` reserva a área do ícone de carrinho. Visual em `static/css/ds.css` (`.btn-flutuante`, `.contador`, `.modal`), só com tokens; exemplo em `/design-system/`.
- Os dados vêm de `loja/context_processors.py::carrinho`, que reaproveita `Carrinho`, `soma_dos_itens` e `quantidade_dos_itens` de `loja/carrinho.py`. Carrinho vazio não consulta o banco.
- Na própria página `/carrinho/` o botão não aparece. O link Carrinho saiu do menu: o botão flutuante faz esse papel.

## 3. Alternativas descartadas
- `<dialog>` com `showModal()`: modal de verdade (prende o foco), mas exige JavaScript para abrir.
- Modal em JavaScript próprio ou biblioteca: código a manter e contra a regra de JavaScript mínimo.
- Buscar os itens por `fetch` ao abrir: mais uma rota JSON e JavaScript, sem ganho para um carrinho pequeno.

## 4. Consequências
- Popover não prende o foco como o `showModal()`; o Tab pode sair do modal. Aceito: Esc e o botão Fechar resolvem.
- Navegador antigo sem `popover` (anterior a 2024) não abre o modal; `/carrinho/` continua acessível pelo redirecionamento depois de Adicionar ao carrinho.
- Toda página consulta a sessão; com itens, uma consulta a mais (`in_bulk`) por página.
