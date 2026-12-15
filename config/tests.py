"""Testes da configuração de produção: fotos (media/) com DEBUG=False, MEDIA_ROOT vazio e página de erro 500. Só dados fictícios."""
import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.views.defaults import server_error


@override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
class MediaEmProducaoTest(SimpleTestCase):
    """Sem esta rota, as fotos dos produtos somem quando o site vai para o ar (DEBUG=False)."""

    def setUp(self):
        self.arquivo = Path(settings.MEDIA_ROOT) / "teste_media_producao.txt"
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        self.arquivo.write_text("foto de teste")
        self.addCleanup(self.arquivo.unlink, missing_ok=True)

    def test_media_abre_com_debug_desligado(self):
        resposta = self.client.get("/media/teste_media_producao.txt")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(b"".join(resposta.streaming_content), b"foto de teste")

    def test_media_inexistente_da_404(self):
        resposta = self.client.get("/media/nao_existe.txt")
        self.assertEqual(resposta.status_code, 404)


class Pagina500Test(SimpleTestCase):
    def test_erro_500_usa_a_pagina_da_doce_lia_sem_o_base(self):
        pedido = RequestFactory().get("/")
        resposta = server_error(pedido)
        self.assertEqual(resposta.status_code, 500)
        self.assertIn("Algo queimou no forno", resposta.content.decode())
        # Sem o base.html: não roda o carrinho (context processor), que pode ser a causa do erro
        self.assertNotIn("carrinho", resposta.content.decode().lower())


class MediaRootVazioTest(SimpleTestCase):
    """DJANGO_MEDIA_ROOT= vazio no .env não pode virar a pasta do projeto (exporia o .env e o banco)."""

    def test_media_root_vazio_usa_a_pasta_media(self):
        ambiente = {**os.environ, "DJANGO_MEDIA_ROOT": "", "DJANGO_SECRET_KEY": "chave-so-para-teste"}
        saida = subprocess.run(
            [sys.executable, "-c",
             "import django; django.setup(); from django.conf import settings; print(settings.MEDIA_ROOT)"],
            env={**ambiente, "DJANGO_SETTINGS_MODULE": "config.settings"},
            cwd=settings.BASE_DIR, capture_output=True, text=True, check=True,
        )
        self.assertEqual(Path(saida.stdout.strip()), Path(settings.BASE_DIR) / "media")
