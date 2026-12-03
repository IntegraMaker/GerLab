"""Categorias de equipamentos e periféricos (SPEC-03 RF-028, UC23; Issue #13).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez,
junto com o registro de auditoria (SPEC-01 RN-001/RF-016).
Quem pode usar (só Administrador) é conferido na rota, pelo @exige.

A checagem "categoria em uso não é excluída" chega na Issue #16 (ALT-004).
"""
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.domain.auditoria import registrar_evento
from app.domain.icones import icone_valido
from app.extensions import db
from app.models import Categoria, TipoCategoria
from app.models.categoria import NOME_MAX

MSG_NOME_REPETIDO = "Já existe uma categoria com este nome."


def listar():
    """Categorias ativas: primeiro as de equipamento, depois as de periférico, por nome."""
    return db.session.execute(
        db.select(Categoria).order_by(Categoria.tipo, func.lower(Categoria.nome))
    ).scalars().all()


def criar(autor, nome, tipo, icone):
    """Cria a categoria. Devolve (categoria, {}) ou (None, {campo: [mensagens]})."""
    nome = _limpar(nome)
    erros = _validar(nome, icone)
    tipo_ok = _tipo(tipo)
    if tipo_ok is None:
        erros["tipo"] = ["Escolha Equipamento ou Periférico."]
    if erros:
        return None, erros

    categoria = Categoria(nome=nome, tipo=tipo_ok, icone=icone)
    if not _gravar(lambda: db.session.add(categoria)):
        return None, {"nome": [MSG_NOME_REPETIDO]}
    registrar_evento(autor, "Categoria", categoria.id, "CRIAR", novo=_foto(categoria))
    return categoria, {}


def editar(autor, categoria, nome, icone):
    """Troca nome e ícone (o tipo é fixo: decisão da Issue #13). Devolve {} ou os erros."""
    nome = _limpar(nome)
    erros = _validar(nome, icone, ignorar_id=categoria.id)
    if erros:
        return erros

    antes = _foto(categoria)
    if nome == categoria.nome and icone == categoria.icone:
        return {}   # nada mudou: nada a registrar

    def mudar():
        categoria.nome, categoria.icone = nome, icone

    if not _gravar(mudar):
        return {"nome": [MSG_NOME_REPETIDO]}
    registrar_evento(autor, "Categoria", categoria.id, "EDITAR", anterior=antes, novo=_foto(categoria))
    return {}


def excluir(autor, categoria):
    """Exclusão lógica (RN-002), depois da tela de confirmação. O nome fica livre."""
    categoria.excluir(autor)
    registrar_evento(autor, "Categoria", categoria.id, "EXCLUIR", anterior=_foto(categoria))


# --- Ajudantes ---------------------------------------------------------------------

def _limpar(nome):
    return (nome or "").strip()


def _tipo(valor):
    try:
        return TipoCategoria(valor)
    except ValueError:
        return None


def _validar(nome, icone, ignorar_id=None):
    erros = {}
    if not nome:
        erros["nome"] = ["Informe o nome."]
    elif len(nome) > NOME_MAX:
        erros["nome"] = [f"O nome pode ter no máximo {NOME_MAX} caracteres."]
    elif _nome_em_uso(nome, ignorar_id):
        erros["nome"] = [MSG_NOME_REPETIDO]
    if not icone_valido(icone):
        erros["icone"] = ["Escolha um ícone da lista."]
    return erros


def _nome_em_uso(nome, ignorar_id):
    """Nome igual entre as ATIVAS, sem diferenciar maiúsculas (excluídas ficam de fora)."""
    consulta = db.select(Categoria.id).where(func.lower(Categoria.nome) == nome.lower())
    if ignorar_id is not None:
        consulta = consulta.where(Categoria.id != ignorar_id)
    return db.session.execute(consulta).first() is not None


def _gravar(mudanca):
    """Aplica a mudança num savepoint. False se o índice único barrou (nome repetido
    gravado por outra pessoa no mesmo instante)."""
    try:
        with db.session.begin_nested():
            mudanca()
    except IntegrityError:
        return False
    return True


def _foto(categoria):
    return {"nome": categoria.nome, "tipo": categoria.tipo.name, "icone": categoria.icone}
