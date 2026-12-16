"""Consultas e totais usados pelo dashboard da equipe."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from .choices import Forma, StatusEncomenda, Zona
from .models import Encomenda, ItemEncomenda


def resumo_painel(periodo=30):
    hoje = timezone.localdate()
    opcoes_periodo = (7, 30, 90)
    try:
        periodo = int(periodo)
    except (TypeError, ValueError):
        periodo = 30
    if periodo not in opcoes_periodo:
        periodo = 30
    inicio = hoje - timedelta(days=periodo - 1)

    encomendas_periodo = Encomenda.objects.filter(
        criada_em__date__range=(inicio, hoje),
    ).exclude(status=StatusEncomenda.CANCELADA)
    total_periodo = Decimal("0.00")
    faturamento_por_dia = {
        inicio + timedelta(days=deslocamento): Decimal("0.00")
        for deslocamento in range(periodo)
    }
    for encomenda in encomendas_periodo.prefetch_related("itens__produto"):
        total = encomenda.total()
        total_periodo += total
        data = timezone.localtime(encomenda.criada_em).date()
        faturamento_por_dia[data] += total

    maior_faturamento = max(faturamento_por_dia.values(), default=Decimal("0.00"))
    historico = [
        {
            "data": data,
            "total": total,
            "altura": round(total / maior_faturamento * 100) if maior_faturamento else 0,
        }
        for data, total in faturamento_por_dia.items()
    ]

    produto_mais_pedido = (
        ItemEncomenda.objects.filter(encomenda__criada_em__date=hoje)
        .exclude(encomenda__status=StatusEncomenda.CANCELADA)
        .values("produto__nome")
        .annotate(quantidade=Sum("quantidade"))
        .order_by("-quantidade", "produto__nome")
        .first()
    )
    pedidos_hoje = Encomenda.objects.filter(criada_em__date=hoje).count()

    entregas_por_zona = {
        linha["zona"]: linha["quantidade"]
        for linha in (
            encomendas_periodo.filter(forma=Forma.ENTREGA, zona__isnull=False)
            .values("zona")
            .annotate(quantidade=Count("id"))
        )
    }
    total_entregas = sum(entregas_por_zona.values())
    regioes = [
        {
            "nome": zona.label,
            "quantidade": entregas_por_zona.get(zona.value, 0),
            "percentual": round(entregas_por_zona.get(zona.value, 0) / total_entregas * 100)
            if total_entregas else 0,
        }
        for zona in Zona
    ]

    return {
        "hoje": hoje,
        "periodo": periodo,
        "opcoes_periodo": opcoes_periodo,
        "pedidos_hoje": pedidos_hoje,
        "produto_mais_pedido": produto_mais_pedido,
        "total_periodo": total_periodo,
        "historico_faturamento": historico,
        "regioes": regioes,
        "total_entregas": total_entregas,
    }
