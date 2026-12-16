# Ajuda: guia do professor E21
"""Views da loja, todas baseadas em classe (CBV): cada página escolhe a classe genérica do Django que já faz o trabalho."""
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from cardapio.models import Produto
from contas.mixins import SoEquipeMixin

from .acesso import guardar_na_sessao, pode_ver_encomenda
from .carrinho import Carrinho, soma_dos_itens
from .conferir import data_aceita, data_aceita_para_itens
from .cookies import (COOKIE_AVISO, VALIDADE_AVISO, apagar_preferencias, encomenda_lembrada, item_lembrado,
                      lembrar_encomenda, lembrar_item)
from .forms import AdicionarAoCarrinhoForm, DiaDoPainelForm, EncomendaForm, ItemForm
from .models import Encomenda, ItemEncomenda
from .relatorios import resumo_painel
from .regras import total_do_dia


def dados_iniciais(request):
    """A encomenda abre com as escolhas lembradas pelos cookies e, para quem entrou, com os dados da conta."""
    iniciais = encomenda_lembrada(request)
    if request.user.is_authenticated:
        iniciais.update({campo: valor for campo, valor in request.user.dados_da_encomenda().items() if valor})
    return iniciais


def ligar_ao_cliente(request, form):
    """Quem está logado fica ligado à encomenda; visitante sem conta deixa o campo usuario vazio."""
    if request.user.is_authenticated:
        form.instance.usuario = request.user


class InicioView(TemplateView):
    template_name = "loja/inicio.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["destaques"] = Produto.objects.filter(disponivel=True)[:3]
        return contexto


class EncomendaView(TemplateView):
    """Conduz a encomenda em três etapas e só grava depois de validar todos os dados."""

    template_name = "loja/encomenda.html"
    ETAPAS = (
        {
            "titulo": "Seus dados",
            "descricao": "Como podemos entrar em contato?",
            "campos_form": ("nome", "telefone"),
            "campos_item": (),
        },
        {
            "titulo": "Entrega",
            "descricao": "Quando e como você quer receber?",
            "campos_form": ("data_entrega", "forma", "zona", "endereco"),
            "campos_item": (),
        },
        {
            "titulo": "Seu pedido",
            "descricao": "Escolha o produto e conte como prefere.",
            "campos_form": ("sem_lactose",),
            "campos_item": ("produto", "sabor", "quantidade", "kg"),
        },
    )

    def get(self, request, *args, **kwargs):
        form = EncomendaForm(initial=dados_iniciais(request))
        item = ItemForm(initial=item_lembrado(request))
        return self.render_etapa(1, form, item)

    def post(self, request, *args, **kwargs):
        try:
            numero_etapa = int(request.POST.get("etapa", "3"))
        except ValueError:
            numero_etapa = 3
        numero_etapa = min(max(numero_etapa, 1), len(self.ETAPAS))
        form = EncomendaForm(request.POST, initial=dados_iniciais(request))
        item = ItemForm(request.POST, initial=item_lembrado(request))

        if request.POST.get("acao") == "voltar":
            return self.render_etapa_com_respostas(max(1, numero_etapa - 1), request.POST)

        if request.POST.get("acao") == "avancar" and numero_etapa < len(self.ETAPAS):
            etapa = self.ETAPAS[numero_etapa - 1]
            campos_completos = form.fields
            form.fields = {nome: campos_completos[nome] for nome in etapa["campos_form"]}
            form_ok = form.is_valid()
            form.fields = campos_completos
            if form_ok:
                return self.render_etapa_com_respostas(numero_etapa + 1, request.POST)
            return self.render_etapa(numero_etapa, form, item)

        form = EncomendaForm(request.POST, initial=dados_iniciais(request))
        item = ItemForm(request.POST, initial=item_lembrado(request))
        form_ok = form.is_valid()  # os dois rodam sempre, para mostrar todos os erros de uma vez
        item_ok = item.is_valid()
        if form_ok and item_ok and data_aceita(form, item):
            ligar_ao_cliente(request, form)
            nova = form.save()
            ItemEncomenda.objects.create(encomenda=nova, **item.cleaned_data)
            guardar_na_sessao(request, nova)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            # os cookies vão neste mesmo objeto: um redirect novo perderia o Set-Cookie
            lembrar_encomenda(request, resposta, nova)
            lembrar_item(request, resposta, item.cleaned_data)
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        if any(campo in form.errors for campo in ("nome", "telefone")):
            numero_etapa = 1
        elif any(campo in form.errors for campo in ("data_entrega", "forma", "zona", "endereco")):
            numero_etapa = 2
        else:
            numero_etapa = 3
        return self.render_etapa(numero_etapa, form, item)

    def render_etapa_com_respostas(self, numero, respostas):
        valores = respostas.dict()
        valores["sem_lactose"] = EncomendaForm.base_fields["sem_lactose"].to_python(
            respostas.get("sem_lactose")
        )
        form = EncomendaForm(initial=valores)
        item = ItemForm(initial=valores)
        return self.render_etapa(numero, form, item)

    def render_etapa(self, numero, form, item):
        etapa = self.ETAPAS[numero - 1]
        visiveis_form = set(etapa["campos_form"])
        visiveis_item = set(etapa["campos_item"])
        campos_ocultos = [
            form[nome] for nome in form.fields if nome not in visiveis_form
        ]
        campos_ocultos.extend(
            item[nome] for nome in item.fields if nome not in visiveis_item
        )
        return self.render_to_response({
            "form": form,
            "item": item,
            "etapa": etapa,
            "numero_etapa": numero,
            "total_etapas": len(self.ETAPAS),
            "campos_form": [form[nome] for nome in etapa["campos_form"]],
            "campos_item": [item[nome] for nome in etapa["campos_item"]],
            "campos_ocultos": campos_ocultos,
            "etapas": self.ETAPAS,
        })


class CarrinhoView(TemplateView):
    """O carrinho da sessão. GET mostra os itens; POST finaliza: confere a data de cada item e grava a encomenda."""

    template_name = "loja/carrinho.html"

    def contexto(self, itens, form):
        return {"itens": itens, "soma": soma_dos_itens(itens), "form": form}

    def get(self, request, *args, **kwargs):
        itens = Carrinho(request).itens()
        return self.render_to_response(self.contexto(itens, EncomendaForm(initial=dados_iniciais(request))))

    def post(self, request, *args, **kwargs):
        carrinho = Carrinho(request)
        itens = carrinho.itens()
        if not itens:
            messages.error(request, "O carrinho está vazio. Escolha os doces no cardápio.")
            return redirect("carrinho")
        form = EncomendaForm(request.POST)
        pedidos = [(item.produto, item.quantidade) for item in itens]
        if form.is_valid() and data_aceita_para_itens(form, pedidos):
            ligar_ao_cliente(request, form)
            nova = carrinho.finalizar(form, itens)
            guardar_na_sessao(request, nova)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            lembrar_encomenda(request, resposta, nova)
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        return self.render_to_response(self.contexto(itens, form))


class CarrinhoAdicionarView(View):
    """Adiciona um produto disponível ao carrinho; bolo de festa exige tamanho. Só POST."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        produto = get_object_or_404(Produto, id=id, disponivel=True)
        form = AdicionarAoCarrinhoForm(request.POST, produto=produto)
        if not form.is_valid():
            if "kg" in form.errors and "quantidade" in form.errors:
                messages.error(request, "Confira a quantidade e escolha o tamanho do bolo de festa.")
            elif "kg" in form.errors:
                messages.error(request, "Escolha o tamanho do bolo de festa antes de adicionar ao carrinho.")
            elif "quantidade" in form.errors:
                messages.error(request, "Quantidade inválida: use um número a partir de 1.")
            else:
                messages.error(request, "Confira os dados do produto.")
            return redirect("cardapio")
        Carrinho(request).somar(produto, form.cleaned_data["quantidade"], form.cleaned_data["kg"])
        messages.success(request, f"{produto.nome} entrou no carrinho.")
        return redirect("carrinho")


class CarrinhoEsvaziarView(View):
    """Botão Esvaziar: é um form POST com a ficha do CSRF, nunca um link."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        Carrinho(request).esvaziar()
        messages.info(request, "O carrinho foi esvaziado.")
        return redirect("carrinho")


class EncomendaOkView(DetailView):
    'Nota Fiscal da encomenda'
    model = Encomenda
    pk_url_kwarg = "id"
    context_object_name = "encomenda"
    template_name = "loja/encomenda_ok.html"

    def get_object(self, queryset=None):
        encomenda = super().get_object(queryset)
        # 404, e não 403: quem não pode ver nem fica sabendo que o número existe
        if not pode_ver_encomenda(self.request, encomenda):
            raise Http404("Encomenda não encontrada.")
        return encomenda


class SobreView(TemplateView):
    template_name = "loja/sobre.html"


class PainelView(SoEquipeMixin, ListView):
    """Área da Dona Lia: as encomendas de um dia (?data=, ou hoje), na ordem em que chegaram, e o total do dia."""

    template_name = "loja/painel.html"
    context_object_name = "encomendas"

    def get(self, request, *args, **kwargs):
        self.form = DiaDoPainelForm(request.GET)
        self.dia = self.form.cleaned_data["data"] if self.form.is_valid() else timezone.localdate()
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        # Os itens e os produtos vêm junto: sem isso, cada linha da tabela faria duas consultas a mais.
        encomendas = Encomenda.objects.filter(data_entrega=self.dia).order_by("criada_em")
        return encomendas.prefetch_related("itens__produto")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["dia"] = self.dia
        contexto["form"] = DiaDoPainelForm(initial={"data": self.dia})
        contexto["total_do_dia"] = total_do_dia(self.object_list)  # RF10
        contexto.update(resumo_painel(self.request.GET.get("periodo", 30)))
        return contexto


class PainelStatusView(SoEquipeMixin, View):
    """Botão Marcar como... do painel. Só POST (GET dá 405). RN09: só aceita o próximo status ou cancelada."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        encomenda = get_object_or_404(Encomenda, id=id)
        novo = request.POST.get("status")
        if novo in encomenda.proximos_status():
            encomenda.status = novo
            encomenda.save(update_fields=["status"])
            messages.success(request, f"Encomenda nº {encomenda.id}: {encomenda.get_status_display().lower()}.")
        else:
            messages.error(request, "Essa mudança de status não é permitida.")
        return redirect(f"{reverse('painel')}?data={encomenda.data_entrega.isoformat()}")


class DesignSystemView(TemplateView):
    template_name = "loja/design_system.html"


class ResponderCookiesView(View):
    """Resposta ao aviso de cookies: grava aviso_cookies e volta para a página de onde o cliente veio. Só POST (GET dá 405)."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        aceitou = request.POST.get("resposta") == "sim"
        destino = request.POST.get("proximo", "/")
        # O destino vem do formulário: só volta para dentro do próprio site, nunca para um endereço de fora.
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = "/"
        resposta = redirect(destino)
        resposta.set_cookie(COOKIE_AVISO, "sim" if aceitou else "nao", max_age=VALIDADE_AVISO, samesite="Lax")
        if aceitou:
            messages.success(request, "Combinado: a próxima encomenda já vem com as suas escolhas marcadas.")
        else:
            apagar_preferencias(resposta)
            messages.info(request, "Tudo bem: não guardamos as suas escolhas.")
        return resposta
