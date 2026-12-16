# Ajuda: guia do professor E20
"""O carrinho na sessão (Encontro 20).

A sessão mora no servidor (tabela django_session); o navegador leva só o cookie sessionid.
Na sessão vai só JSON: linhas com id, quantidade e, para bolo de festa, o tamanho; nunca o objeto Produto.
"""
from decimal import Decimal, InvalidOperation

from django.db import transaction

from cardapio.choices import Categoria
from cardapio.models import Produto

from .choices import TamanhoBolo
from .models import ItemEncomenda

CHAVE_DA_SESSAO = "carrinho"
QUANTIDADE_MAXIMA = 50  # por linha, o mesmo limite do ItemForm


def cabe_no_carrinho(produto):
    return produto.disponivel


class Carrinho:
    def __init__(self, request):
        self.sessao = request.session
        self.linhas = self.sessao.get(CHAVE_DA_SESSAO, [])

    def linha_do(self, produto_id, kg=None):
        tamanho = format(kg.normalize(), "f") if kg is not None else None
        for linha in self.linhas:
            if linha["produto"] == produto_id and linha.get("kg") == tamanho:
                return linha
        return None

    def somar(self, produto, quantidade, kg=None):
        """Soma na linha do produto e tamanho (ou cria a linha), até o máximo."""
        linha = self.linha_do(produto.id, kg)
        if linha is None:
            linha = {"produto": produto.id, "qtd": 0}
            if kg is not None:
                linha["kg"] = format(kg.normalize(), "f")
            self.linhas.append(linha)
        linha["qtd"] = min(linha["qtd"] + quantidade, QUANTIDADE_MAXIMA)
        self.sessao[CHAVE_DA_SESSAO] = self.linhas  # reatribui: assim o Django percebe que a sessão mudou

    def itens(self):
        """Cada linha vira um ItemEncomenda, ainda sem gravar. Produto indisponível e tamanhos inválidos ficam de fora."""
        produtos = Produto.objects.in_bulk([linha["produto"] for linha in self.linhas])  # uma consulta só
        itens = []
        for linha in self.linhas:
            produto = produtos.get(linha["produto"])
            if produto is not None and cabe_no_carrinho(produto):
                kg = None
                if produto.categoria == Categoria.FESTA:
                    try:
                        kg = Decimal(linha["kg"])
                    except (KeyError, InvalidOperation, TypeError):
                        continue
                    if not kg.is_finite() or kg not in TamanhoBolo.values:
                        continue
                itens.append(ItemEncomenda(produto=produto, quantidade=linha["qtd"], kg=kg))
        return itens

    def esvaziar(self):
        self.sessao.pop(CHAVE_DA_SESSAO, None)  # pop, e não del: não quebra se o carrinho já estava vazio

    @transaction.atomic
    def finalizar(self, form, itens):
        """Grava a encomenda e todos os itens, tudo ou nada, e esvazia o carrinho."""
        encomenda = form.save()
        for item in itens:
            item.encomenda = encomenda
        ItemEncomenda.objects.bulk_create(itens)
        self.esvaziar()
        return encomenda


def soma_dos_itens(itens):
    """Soma dos subtotais, sem a taxa: a taxa depende da forma e da zona, escolhidas ao finalizar."""
    return sum((item.subtotal() for item in itens), 0)


def quantidade_dos_itens(itens):
    """Quantas unidades há no carrinho, somando as linhas: é o número do contador do botão flutuante."""
    return sum(item.quantidade for item in itens)
