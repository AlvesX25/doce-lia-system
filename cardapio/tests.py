# Ajuda: ninguém
"""Testes do cardápio: a página com o filtro por categoria e o JSON."""
import os
import shutil
import tempfile
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .choices import Categoria
from .models import Produto


class CardapioTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"))
        Produto.objects.create(nome="Canjica", categoria=Categoria.SAO_JOAO, preco=Decimal("10.00"), disponivel=False)

    def test_lista_so_os_disponiveis(self):
        resposta = self.client.get(reverse("cardapio"))
        self.assertEqual(len(resposta.context["produtos"]), 2)

    def test_filtra_por_categoria(self):
        resposta = self.client.get(reverse("cardapio"), {"categoria": Categoria.POTE})
        self.assertEqual([p.nome for p in resposta.context["produtos"]], ["Brigadeiro de pote"])
        self.assertEqual(resposta.context["categoria"], Categoria.POTE)

    def test_produtos_sem_foto_usam_a_imagem_fixa_da_categoria(self):
        resposta = self.client.get(reverse("cardapio"))
        self.assertContains(resposta, "img/bolodepote.png")
        self.assertContains(resposta, "img/bolo.png")

    def test_produtos_tem_botao_e_bolo_de_festa_pede_tamanho(self):
        resposta = self.client.get(reverse("cardapio"))
        festa = Produto.objects.get(categoria=Categoria.FESTA)
        self.assertContains(resposta, f'action="{reverse("carrinho_adicionar", args=[festa.id])}"')
        self.assertContains(resposta, 'name="kg"')
        self.assertContains(resposta, "Escolha o tamanho")
        self.assertContains(resposta, "Adicionar ao carrinho")

    def test_json_traz_todos_os_produtos(self):
        dados = self.client.get(reverse("api_todos_produtos")).json()
        self.assertEqual(dados["qtd_produtos"], 3)
        self.assertIn("12.00", [p["preco"] for p in dados["produtos"]])


GIF_1PX = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00"
           b",\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")


class ImagemDoProdutoTest(TestCase):
    """Trocar, limpar ou apagar o produto tira o arquivo antigo da pasta media/ (cardapio/signals.py)."""

    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        ajuste = override_settings(MEDIA_ROOT=self.pasta)
        ajuste.enable()
        self.addCleanup(ajuste.disable)
        self.addCleanup(shutil.rmtree, self.pasta, ignore_errors=True)

    def foto(self, nome):
        return SimpleUploadedFile(nome, GIF_1PX, content_type="image/gif")

    def novo_produto(self, nome_foto="antiga.gif"):
        with self.captureOnCommitCallbacks(execute=True):
            return Produto.objects.create(nome="Bolo teste", categoria=Categoria.FESTA,
                                          preco=Decimal("90.00"), imagem=self.foto(nome_foto))

    def existe(self, nome):
        return os.path.exists(os.path.join(self.pasta, nome))

    def test_trocar_a_imagem_apaga_a_antiga(self):
        produto = self.novo_produto()
        antiga = produto.imagem.name
        produto.imagem = self.foto("nova.gif")
        with self.captureOnCommitCallbacks(execute=True):
            produto.save()
        self.assertFalse(self.existe(antiga))
        self.assertTrue(self.existe(produto.imagem.name))

    def test_limpar_a_imagem_apaga_o_arquivo(self):
        produto = self.novo_produto()
        antiga = produto.imagem.name
        produto.imagem = ""
        with self.captureOnCommitCallbacks(execute=True):
            produto.save()
        self.assertFalse(self.existe(antiga))

    def test_salvar_sem_trocar_mantem_a_imagem(self):
        produto = self.novo_produto()
        produto.preco = Decimal("95.00")
        with self.captureOnCommitCallbacks(execute=True):
            produto.save()
        self.assertTrue(self.existe(produto.imagem.name))

    def test_apagar_o_produto_apaga_a_imagem(self):
        produto = self.novo_produto()
        antiga = produto.imagem.name
        with self.captureOnCommitCallbacks(execute=True):
            produto.delete()
        self.assertFalse(self.existe(antiga))

    def test_imagem_usada_por_outro_produto_fica(self):
        produto = self.novo_produto()
        Produto.objects.create(nome="Outro", categoria=Categoria.FESTA, preco=Decimal("1.00"), imagem=produto.imagem.name)
        antiga = produto.imagem.name
        with self.captureOnCommitCallbacks(execute=True):
            produto.delete()
        self.assertTrue(self.existe(antiga))

    def test_trocar_pelo_admin_apaga_a_antiga(self):
        produto = self.novo_produto()
        antiga = produto.imagem.name
        self.client.force_login(get_user_model().objects.create_superuser("dona", "dona@exemplo.com", "x"))
        dados = {"nome": produto.nome, "categoria": produto.categoria, "descricao": "", "preco": "90.00",
                 "unidade": "unidade", "disponivel": "on", "imagem": self.foto("nova.gif")}
        with self.captureOnCommitCallbacks(execute=True):
            resposta = self.client.post(reverse("admin:cardapio_produto_change", args=[produto.pk]), dados)
        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(self.existe(antiga))

    def test_comando_lista_e_apaga_as_orfas(self):
        produto = self.novo_produto()
        orfa = default_storage.save("produtos/esquecida.gif", self.foto("esquecida.gif"))
        saida = StringIO()
        call_command("limpar_imagens_orfas", stdout=saida)
        self.assertIn(orfa, saida.getvalue())
        self.assertTrue(self.existe(orfa))
        call_command("limpar_imagens_orfas", "--apagar", stdout=StringIO())
        self.assertFalse(self.existe(orfa))
        self.assertTrue(self.existe(produto.imagem.name))


class CategoriaLembradaTest(TestCase):
    """Encontro 19: o cardápio abre na última categoria vista, só com o aceite do aviso de cookies."""

    @classmethod
    def setUpTestData(cls):
        Produto.objects.create(nome="Bolo de pote teste", categoria=Categoria.POTE, preco=Decimal("9.00"))
        Produto.objects.create(nome="Bolo de festa teste", categoria=Categoria.FESTA, preco=Decimal("90.00"))

    def nomes(self, resposta):
        return [p.nome for p in resposta.context["produtos"]]

    def test_com_aceite_lembra_a_categoria(self):
        self.client.cookies["aviso_cookies"] = "sim"
        resposta = self.client.get(reverse("cardapio"), {"categoria": Categoria.FESTA})
        self.assertEqual(resposta.cookies["categoria_preferida"].value, "festa")
        self.assertEqual(self.nomes(self.client.get(reverse("cardapio"))), ["Bolo de festa teste"])

    def test_todos_mostra_tudo_e_esquece_a_categoria(self):
        self.client.cookies["aviso_cookies"] = "sim"
        self.client.cookies["categoria_preferida"] = "festa"
        resposta = self.client.get(reverse("cardapio"), {"categoria": "todos"})
        self.assertEqual(len(self.nomes(resposta)), 2)
        self.assertEqual(resposta.cookies["categoria_preferida"].value, "")

    def test_sem_aceite_nao_grava_e_valor_inventado_e_ignorado(self):
        resposta = self.client.get(reverse("cardapio"), {"categoria": Categoria.FESTA})
        self.assertNotIn("categoria_preferida", resposta.cookies)
        self.client.cookies["categoria_preferida"] = "Maria"
        self.assertEqual(len(self.nomes(self.client.get(reverse("cardapio")))), 2)


class FixtureProdutosTest(TestCase):
    """python manage.py loaddata produtos: carrega o cardápio do kit (o guia do E18 usa o Bolo de pote e o Bolo de festa)."""

    fixtures = ["produtos"]

    def test_carrega_os_produtos_do_kit(self):
        self.assertEqual(Produto.objects.count(), 25)
        self.assertEqual(Produto.objects.get(nome="Bolo de pote").preco, Decimal("9.00"))
        self.assertEqual(Produto.objects.get(nome="Bolo de festa").preco, Decimal("90.00"))
        self.assertFalse(Produto.objects.exclude(imagem="").exists())  # sem foto: o zip não leva a pasta media/
