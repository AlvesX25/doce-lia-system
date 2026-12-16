# Ajuda: guia do professor E20
"""Views do cardápio, baseadas em classe (CBV): a página com a lista e o JSON para quem consome por API."""
from django.http import JsonResponse
from django.views import View
from django.views.generic import ListView

from loja.cookies import COOKIE_CATEGORIA, categoria_lembrada, gravar_preferencia
from loja.forms import AdicionarAoCarrinhoForm

from .choices import Categoria
from .models import Produto

## CBV - Classed-based view
class CardapioView(ListView):
    """Produtos disponíveis; ?categoria=pote filtra e ?categoria=todos mostra tudo.

    Sem ?categoria, abre na categoria do cookie categoria_preferida (só existe com o aceite do aviso).
    """

    template_name = "cardapio/cardapio.html"
    context_object_name = "produtos"
    TODAS = "todos"

    def get(self, request, *args, **kwargs):
        pedida = request.GET.get("categoria")
        if pedida is None:
            self.categoria = categoria_lembrada(request) or ""
        else:
            self.categoria = "" if pedida == self.TODAS else pedida
        resposta = super().get(request, *args, **kwargs)
        if self.categoria in Categoria.values:
            gravar_preferencia(request, resposta, COOKIE_CATEGORIA, self.categoria)
        elif pedida == self.TODAS:
            resposta.delete_cookie(COOKIE_CATEGORIA)  # escolheu ver tudo: esquecer não precisa de aceite
        return resposta

    def get_queryset(self):
        produtos = Produto.objects.filter(disponivel=True)
        if self.categoria:
            produtos = produtos.filter(categoria=self.categoria)
        return produtos

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["categorias"] = Categoria.choices
        contexto["categoria"] = self.categoria
        contexto["todas"] = self.TODAS
        contexto["festa"] = Categoria.FESTA  # bolo de festa exige tamanho, escolhido no cartão do produto
        # auto_id=False: o mesmo form em todo cartão, sem id repetido; o <label> em volta liga o rótulo ao campo
        contexto["form_carrinho"] = AdicionarAoCarrinhoForm(auto_id=False)
        return contexto


class CardapioJsonView(View):
    def get(self, request, *args, **kwargs):
        # O JSON não sabe o que é um QuerySet: cada produto vira um dicionário.
        produtos = [
            {
                "id": produto.id,
                "nome": produto.nome,
                "categoria": produto.categoria,
                "descricao": produto.descricao,
                "preco": produto.preco,  # Decimal: o JsonResponse envia como texto ("9.00")
            }
            for produto in Produto.objects.all()
        ]
        return JsonResponse({"produtos": produtos, "qtd_produtos": len(produtos)})
