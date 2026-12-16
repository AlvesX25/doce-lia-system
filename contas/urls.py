# Ajuda: guia do professor E21
from django.urls import path

from . import views

urlpatterns = [
    path("minha-conta/", views.MinhaContaView.as_view(), name="minha_conta"),
    path("cadastro/", views.CadastroView.as_view(), name="cadastro"),
    path("login/", views.EntrarView.as_view(), name="login"),
    path("logout/", views.SairView.as_view(), name="logout"),
]
