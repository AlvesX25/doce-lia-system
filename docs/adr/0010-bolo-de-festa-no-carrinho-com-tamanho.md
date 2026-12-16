# ADR 0010 — Bolo de festa pode ser guardado no carrinho com tamanho

Data: 2026-12-15 · Status: aceito · Commits/Branch: main

## 1. Contexto
O bolo de festa precisa de um tamanho obrigatório (1, 1,5, 2 ou 3 kg). Antes, esse requisito impedia adicioná-lo ao carrinho, embora o cliente pudesse querer montar o pedido e finalizar depois.

## 2. Decisão
- O cartão do bolo de festa oferece o seletor de tamanho e o botão Adicionar ao carrinho.
- O servidor valida o tamanho com `TamanhoBolo`; a sessão guarda o peso como texto junto do id do produto e da quantidade.
- Produto e tamanho identificam uma linha do carrinho. O mesmo bolo em dois tamanhos fica em linhas distintas; adicionar novamente o mesmo tamanho soma a quantidade.
- O subtotal usa o preço por kg, o peso e a quantidade, seguindo RN10.

## 3. Alternativas descartadas
- Manter o bolo de festa fora do carrinho: obriga a começar a encomenda antes de poder decidir o restante pedido.
- Uma única linha por produto: mistura quantidades de tamanhos diferentes e não permite calcular o subtotal corretamente.

## 4. Consequências
- A sessão continua guardando apenas valores simples, sem objetos `Produto`; itens antigos sem tamanho continuam válidos para produtos que não são bolos de festa.
- O limite de quantidade de 50 é aplicado por produto e tamanho.
- RN02 continua contando a quantidade de bolos de festa por encomenda, independentemente do peso.
