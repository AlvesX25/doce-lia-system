# Ajuda: guia do professor E21
"""Cadastro, login e logout. A mesma tela de login serve à Dona Lia (equipe) e ao cliente."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, resolve_url
from django.views.generic import CreateView, TemplateView

from loja.choices import StatusEncomenda
from loja.models import Encomenda
from .forms import CadastroForm


class MinhaContaView(LoginRequiredMixin, TemplateView):
    template_name = "contas/minha_conta.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        encomendas = list(
            Encomenda.objects.filter(usuario=self.request.user)
            .prefetch_related("itens__produto")
            .order_by("-criada_em")
        )
        finalizados = (StatusEncomenda.ENTREGUE, StatusEncomenda.CANCELADA)
        contexto["encomendas"] = encomendas
        contexto["pedidos_em_andamento"] = [e for e in encomendas if e.status not in finalizados]
        contexto["historico_pedidos"] = [e for e in encomendas if e.status in finalizados]
        contexto["avisos"] = encomendas
        return contexto


class CadastroView(CreateView):
    """Cria a conta do cliente (nunca da equipe: is_staff fica False) e já entra com ela."""

    form_class = CadastroForm
    template_name = "contas/cadastro.html"

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            messages.info(request, "Você já está com a sua conta aberta.")
            return redirect("inicio")
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        usuario = form.save()
        login(self.request, usuario)
        messages.success(self.request, f"Conta criada! Olá, {usuario.first_name}.")
        return redirect("inicio")

    def form_invalid(self, form):
        messages.error(self.request, "A conta não foi criada. Confira os campos marcados.")
        return super().form_invalid(form)


class EntrarView(LoginView):
    """Login com o resultado em mensagem (toast). Sem ?next=: a equipe vai para o painel, o cliente para o início."""

    def get_default_redirect_url(self):
        if self.request.user.is_staff:
            return resolve_url("painel")
        return super().get_default_redirect_url()

    def form_valid(self, form):
        usuario = form.get_user()
        messages.success(self.request, f"Olá, {usuario.first_name or usuario.get_username()}! Você entrou.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Usuário ou senha errados. Maiúscula e minúscula fazem diferença.")
        return super().form_invalid(form)


class SairView(LogoutView):
    """Logout com aviso de saída (toast). O carrinho sai junto: o logout apaga a sessão inteira."""

    def post(self, request, *args, **kwargs):
        resposta = super().post(request, *args, **kwargs)
        messages.info(request, "Você saiu da sua conta.")
        return resposta
