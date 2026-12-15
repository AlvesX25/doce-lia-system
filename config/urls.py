"""Rotas do projeto (a recepção do prédio).

admin/ e contas/ (cadastro, login e logout, no app contas) ficam aqui; o resto vai para os apps, pelo include.
"""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("contas/", include("contas.urls")),  # antes do auth.urls: cadastro, login e logout com mensagem
    path("contas/", include("django.contrib.auth.urls")),
    path("cardapio/", include("cardapio.urls")),
    # Fotos dos produtos (media/), também com DEBUG=False. O WhiteNoise serve só o static, não o que é
    # enviado pelo admin. Num site grande as fotos iriam para um serviço próprio (ex.: Azure Blob Storage);
    # numa loja pequena, o próprio Django dá conta.
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    path("", include("loja.urls")),
]
