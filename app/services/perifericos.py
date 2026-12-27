"""Periféricos (SPEC-03 RF-007, UC14 FA1; Issue #16, Etapa 2).

Nenhuma função faz commit: quem chama (a rota) confirma tudo junto com o log
de auditoria (SPEC-01 RN-001/RF-016). Quem pode usar (só Administrador) é
conferido na rota, pelo @exige.

Regras:
- Nome obrigatório (até 60 caracteres) e categoria do tipo PERIFERICO.
- Vinculado a um equipamento ativo; fica na sala dele. Sem status próprio.
- Na edição mudam só nome e categoria. Trocar de equipamento é uma transferência
  (app/services/layout.py, Issue #22).
- Excluir (Etapa 3) é lógico (RN-002), depois da tela de confirmação.
"""
from sqlalchemy import func

from app.domain.auditoria import registrar_evento
from app.extensions import db
from app.models import Categoria, Equipamento, Periferico, TipoCategoria
from app.models.periferico import NOME_MAX
from app.services.equipamentos import categoria_travada

MSG_CATEGORIA = "Escolha uma categoria de periférico."
MSG_EQUIPAMENTO_EXCLUIDO = "Este equipamento foi excluído; o periférico não foi cadastrado."


def categorias_de_periferico():
    """Categorias ativas que um periférico pode usar (as do tipo PERIFERICO)."""
    return db.session.execute(
        db.select(Categoria).where(Categoria.tipo == TipoCategoria.PERIFERICO)
        .order_by(func.lower(Categoria.nome))
    ).scalars().all()


def por_equipamento(sala):
    """{id do equipamento: [periféricos ativos, por nome]} dos equipamentos da sala."""
    perifericos = db.session.execute(
        db.select(Periferico).join(Equipamento, Periferico.equipamento_id == Equipamento.id)
        .where(Equipamento.sala_id == sala.id)
        .order_by(func.lower(Periferico.nome), Periferico.id)
    ).scalars().all()
    grupos = {}
    for periferico in perifericos:
        grupos.setdefault(periferico.equipamento_id, []).append(periferico)
    return grupos


def criar(autor, equipamento, nome, categoria_id):
    """Cria o periférico. Devolve (periferico, {}) ou (None, {campo: [mensagens]})."""
    dados, erros = _validar(nome, categoria_id)
    if erros:
        return None, erros
    # Se o equipamento estiver sendo excluído agora, espera e então recusa.
    ativo = db.session.execute(
        db.select(Equipamento.id).where(Equipamento.id == equipamento.id)
        .with_for_update(key_share=True)
    ).first()
    if ativo is None:
        return None, {"geral": [MSG_EQUIPAMENTO_EXCLUIDO]}
    periferico = Periferico(equipamento_id=equipamento.id, **dados)
    db.session.add(periferico)
    db.session.flush()   # gera o id para o log
    registrar_evento(autor, "Periferico", periferico.id, "CRIAR", novo=retrato(periferico))
    return periferico, {}


def editar(autor, periferico, nome, categoria_id):
    """Altera nome e categoria. Devolve {} ou {campo: [mensagens]}."""
    dados, erros = _validar(nome, categoria_id)
    if erros:
        return erros
    if all(getattr(periferico, campo) == valor for campo, valor in dados.items()):
        return {}   # nada mudou: nada a registrar
    antes = retrato(periferico)
    for campo, valor in dados.items():
        setattr(periferico, campo, valor)
    registrar_evento(autor, "Periferico", periferico.id, "EDITAR",
                     anterior=antes, novo=retrato(periferico))
    return {}


def excluir(autor, periferico):
    """Exclusão lógica (RN-002), depois da tela de confirmação."""
    exclusao_id = periferico.excluir(autor)
    registrar_evento(autor, "Periferico", periferico.id, "EXCLUIR", anterior=retrato(periferico),
                     novo={"exclusao_id": str(exclusao_id)})


# --- Ajudantes ---------------------------------------------------------------------

def _validar(nome, categoria_id):
    nome = (nome or "").strip()
    categoria = _categoria(categoria_id)
    erros = {}
    if not nome:
        erros["nome"] = ["Informe o nome."]
    elif len(nome) > NOME_MAX:
        erros["nome"] = [f"O nome pode ter no máximo {NOME_MAX} caracteres."]
    if categoria is None:
        erros["categoria"] = [MSG_CATEGORIA]
    return {"nome": nome, "categoria_id": categoria.id if categoria else None}, erros


def _categoria(categoria_id):
    """Categoria ativa do tipo PERIFERICO, ou None (inexistente, excluída ou de equipamento)."""
    categoria = categoria_travada(categoria_id)
    if categoria is None or categoria.tipo != TipoCategoria.PERIFERICO:
        return None
    return categoria


def retrato(periferico):
    """Os dados do periférico neste instante, para o log de auditoria."""
    return {"nome": periferico.nome, "categoria_id": periferico.categoria_id,
            "equipamento_id": periferico.equipamento_id}
