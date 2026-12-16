"""Testes das contas (E21): cadastro do cliente e a encomenda ligada a quem entrou. Só dados fictícios."""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from cardapio.choices import Categoria
from cardapio.models import Produto
from loja.choices import Forma, StatusEncomenda, Zona
from loja.models import Encomenda, ItemEncomenda

Usuario = get_user_model()


def mensagens(resposta):
    return [(m.tags, str(m)) for m in get_messages(resposta.wsgi_request)]


class CadastroTest(TestCase):
    def dados(self, **extra):
        base = {"username": "cliente.teste", "first_name": "Cliente Teste", "email": "cliente@exemplo.com",
                "telefone": "00000000000", "endereco": "Rua Exemplo, 100", "zona": Zona.ZONA_2,
                "password1": "senha-teste-123", "password2": "senha-teste-123"}
        base.update(extra)
        return base

    def test_usuario_e_o_model_do_projeto(self):
        self.assertEqual(Usuario._meta.label, "contas.Usuario")

    def test_cadastro_abre(self):
        self.assertContains(self.client.get(reverse("cadastro")), "Criar conta")

    def test_cadastro_cria_cliente_entra_e_avisa(self):
        resposta = self.client.post(reverse("cadastro"), self.dados())
        self.assertRedirects(resposta, reverse("inicio"))
        usuario = Usuario.objects.get()
        self.assertEqual(usuario.telefone, "(00) 00000-0000")
        self.assertFalse(usuario.is_staff)  # cadastro do site nunca cria conta da equipe
        self.assertTrue(usuario.check_password("senha-teste-123"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.pk)
        self.assertIn(("sucesso", "Conta criada! Olá, Cliente Teste."), mensagens(resposta))

    def test_is_staff_no_post_e_ignorado(self):
        self.client.post(reverse("cadastro"), self.dados(is_staff="on"))
        self.assertFalse(Usuario.objects.get().is_staff)

    def test_nome_e_telefone_sao_obrigatorios(self):
        resposta = self.client.post(reverse("cadastro"), self.dados(first_name="", telefone=""))
        self.assertFalse(Usuario.objects.exists())
        self.assertIn("first_name", resposta.context["form"].errors)
        self.assertIn("telefone", resposta.context["form"].errors)
        self.assertIn(("erro", "A conta não foi criada. Confira os campos marcados."), mensagens(resposta))

    def test_senhas_diferentes_recusadas(self):
        resposta = self.client.post(reverse("cadastro"), self.dados(password2="outra-senha-456"))
        self.assertFalse(Usuario.objects.exists())
        self.assertIn("password2", resposta.context["form"].errors)

    def test_usuario_repetido_recusado(self):
        Usuario.objects.create_user("cliente.teste", password="senha-teste-123")
        resposta = self.client.post(reverse("cadastro"), self.dados())
        self.assertEqual(Usuario.objects.count(), 1)
        self.assertIn("username", resposta.context["form"].errors)

    def test_quem_ja_entrou_volta_para_o_inicio(self):
        self.client.force_login(Usuario.objects.create_user("cliente", password="senha-teste-123"))
        self.assertRedirects(self.client.get(reverse("cadastro")), reverse("inicio"))


class EncomendaDoClienteTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123", first_name="Cliente Teste",
                                                  telefone="(00) 00000-0000", endereco="Rua Exemplo, 100", zona=Zona.ZONA_1)

    def dados(self):
        return {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": (date.today() + timedelta(days=10)).isoformat(),
                "forma": Forma.RETIRADA, "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 1}

    def nova_encomenda(self, usuario, status):
        return Encomenda.objects.create(
            nome="Cliente Teste",
            telefone="(00) 00000-0000",
            data_entrega=date.today() + timedelta(days=10),
            forma=Forma.RETIRADA,
            status=status,
            usuario=usuario,
        )

    def test_minha_conta_exige_login(self):
        self.assertRedirects(
            self.client.get(reverse("minha_conta")),
            f"{reverse('login')}?next={reverse('minha_conta')}",
        )

    def test_link_minha_conta_fica_depois_de_encomenda_sem_exigir_login(self):
        conteudo = self.client.get(reverse("inicio")).content.decode()
        self.assertLess(conteudo.index('href="/encomenda/"'), conteudo.index('href="/contas/minha-conta/"'))
        self.assertLess(conteudo.index('href="/contas/minha-conta/"'), conteudo.index('href="/sobre/"'))

    def test_minha_conta_separa_pedidos_e_mostra_somente_os_do_cliente(self):
        em_andamento = self.nova_encomenda(self.cliente, StatusEncomenda.CONFIRMADA)
        historico = self.nova_encomenda(self.cliente, StatusEncomenda.ENTREGUE)
        outro_cliente = Usuario.objects.create_user("outro-cliente", password="senha-teste-456")
        encomenda_de_outro = self.nova_encomenda(outro_cliente, StatusEncomenda.RECEBIDA)
        ItemEncomenda.objects.create(encomenda=em_andamento, produto=self.pote, quantidade=1)
        self.client.force_login(self.cliente)

        resposta = self.client.get(reverse("minha_conta"))

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual([e.pk for e in resposta.context["pedidos_em_andamento"]], [em_andamento.pk])
        self.assertEqual([e.pk for e in resposta.context["historico_pedidos"]], [historico.pk])
        self.assertEqual({e.pk for e in resposta.context["encomendas"]}, {em_andamento.pk, historico.pk})
        self.assertNotContains(resposta, f"Encomenda nº {encomenda_de_outro.pk}")
        self.assertContains(resposta, "R$ 12,00")
        self.assertContains(resposta, "confirmada")
        self.assertContains(resposta, 'class="btn" href="/encomenda/')
        self.assertNotContains(resposta, "btn--secundario")

    def test_formulario_vem_com_os_dados_da_conta(self):
        self.client.force_login(self.cliente)
        iniciais = self.client.get(reverse("encomenda")).context["form"].initial
        self.assertEqual(iniciais["nome"], "Cliente Teste")
        self.assertEqual(iniciais["telefone"], "(00) 00000-0000")
        self.assertEqual(iniciais["zona"], Zona.ZONA_1)

    def test_encomenda_de_quem_entrou_fica_ligada_a_conta(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        self.assertEqual(Encomenda.objects.get().usuario, self.cliente)

    def test_carrinho_de_quem_entrou_fica_ligado_a_conta(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("carrinho_adicionar", args=[self.pote.id]), {"quantidade": 2})
        dados = {k: v for k, v in self.dados().items() if k not in ("produto", "sabor", "quantidade")}
        self.client.post(reverse("carrinho"), dados)
        self.assertEqual(Encomenda.objects.get().usuario, self.cliente)

    def test_visitante_compra_sem_conta(self):
        self.client.post(reverse("encomenda"), self.dados())
        self.assertIsNone(Encomenda.objects.get().usuario)

    def test_apagar_a_conta_nao_apaga_a_encomenda(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        self.cliente.delete()
        self.assertIsNone(Encomenda.objects.get().usuario)
