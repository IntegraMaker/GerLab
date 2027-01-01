"""Ocorrências: registrar, listar e ocultar (SPEC-06 RF-015, UC08; Issue #25).

Nenhuma função faz commit: a rota confirma a mudança e o log juntos (SPEC-01 RF-016).
Quem pode usar cada uma é conferido na rota, pelo @exige.

O log de auditoria não pode ser alterado. Por isso ele NÃO guarda o texto da ocorrência nem
a justificativa da ocultação: se houver um dado pessoal ali, ocultar resolve (Issue #24).
"""
from flask import current_app

from app.domain.auditoria import registrar_evento
from app.domain.erros import ConflitoDeEstado
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.extensions import db
from app.models import Equipamento, Ocorrencia, Periferico
from app.services import imagens

RECENTES = 5              # quantas aparecem ao lado da planta (decisão da Issue #25)
JUSTIFICATIVA_MAX = 500

MSG_TEXTO = "Escreva o que aconteceu."
MSG_PERIFERICO = "Escolha um periférico ligado a este equipamento."
MSG_JUSTIFICATIVA = "Escreva por que a ocorrência deve ser ocultada."


def registrar(autor, equipamento, texto, periferico_id=None, foto=None):
    """Grava a ocorrência; o status não muda. Devolve (ocorrencia, {}) ou (None, {campo: mensagem}).

    `foto`: o arquivo enviado, ou None. Pode levantar ImagemInvalida / ImagemGrandeDemais.
    """
    texto = _limpar(texto)
    maximo = current_app.config["OCORRENCIA_MAX_CARACTERES"]
    erros = {}
    if not texto:
        erros["texto"] = MSG_TEXTO
    elif len(texto) > maximo:
        erros["texto"] = f"O texto pode ter no máximo {maximo} caracteres. O enviado tem {len(texto)}."

    # Trava o equipamento: ninguém o exclui enquanto a ocorrência é gravada.
    ativo = db.session.execute(db.select(Equipamento.id).where(Equipamento.id == equipamento.id)
                               .with_for_update()).first()
    if ativo is None:
        raise ConflitoDeEstado("O equipamento foi excluído.")
    periferico, valido = _periferico(equipamento, periferico_id)
    if not valido:
        erros["periferico"] = MSG_PERIFERICO
    if erros:
        return None, erros

    # A foto por último: se algo acima recusar, nenhum arquivo fica perdido na pasta.
    nome_foto = imagens.salvar(foto) if foto is not None and foto.filename else None
    ocorrencia = Ocorrencia(equipamento_id=equipamento.id, autor_id=autor.id, texto=texto,
                            periferico_id=periferico, foto=nome_foto)
    db.session.add(ocorrencia)
    db.session.flush()   # gera o id para o log
    registrar_evento(autor, "Ocorrencia", ocorrencia.id, "CRIAR", novo={
        "equipamento_id": equipamento.id, "periferico_id": periferico,
        "com_foto": nome_foto is not None})
    return ocorrencia, {}


def buscar(ocorrencia_id):
    """A ocorrência, oculta ou não; None se não existe."""
    return db.session.execute(
        db.select(Ocorrencia).where(Ocorrencia.id == ocorrencia_id),
        execution_options={INCLUIR_EXCLUIDOS: True}).scalar_one_or_none()


def ocultar(autor, ocorrencia, justificativa):
    """Esconde a ocorrência de quem não é Administrador. Devolve a mensagem de erro, ou None."""
    justificativa = _limpar(justificativa)
    if not justificativa:
        return MSG_JUSTIFICATIVA
    if len(justificativa) > JUSTIFICATIVA_MAX:
        return f"A justificativa pode ter no máximo {JUSTIFICATIVA_MAX} caracteres."
    # Trava e relê: se outro Administrador ocultou primeiro, a justificativa dele fica.
    db.session.execute(
        db.select(Ocorrencia).where(Ocorrencia.id == ocorrencia.id).with_for_update()
        .execution_options(populate_existing=True, **{INCLUIR_EXCLUIDOS: True})).scalar_one()
    if ocorrencia.excluido:
        raise ConflitoDeEstado("A ocorrência já foi ocultada.")
    ocorrencia.excluir(autor)
    ocorrencia.justificativa_ocultacao = justificativa
    registrar_evento(autor, "Ocorrencia", ocorrencia.id, "OCULTAR",
                     anterior={"equipamento_id": ocorrencia.equipamento_id, "oculta": False},
                     novo={"equipamento_id": ocorrencia.equipamento_id, "oculta": True})
    return None


# --- Consultas: as ocultas ficam de fora, pelo filtro padrão da exclusão lógica ----------

def ultima(equipamento):
    return db.session.execute(
        db.select(Ocorrencia).where(Ocorrencia.equipamento_id == equipamento.id)
        .order_by(Ocorrencia.criada_em.desc(), Ocorrencia.id.desc()).limit(1)
    ).scalar_one_or_none()


def recentes_da_sala(sala):
    """As mais novas dos equipamentos que estão na sala agora."""
    return db.session.execute(
        db.select(Ocorrencia).join(Ocorrencia.equipamento)
        .where(Equipamento.sala_id == sala.id, Equipamento.deleted_at.is_(None))
        .order_by(Ocorrencia.criada_em.desc(), Ocorrencia.id.desc()).limit(RECENTES)
    ).scalars().all()


def do_equipamento(equipamento, com_ocultas=False):
    """Todas, para o histórico. `com_ocultas`: só para quem pode moderar."""
    return db.session.execute(
        db.select(Ocorrencia).where(Ocorrencia.equipamento_id == equipamento.id)
        .order_by(Ocorrencia.criada_em.desc(), Ocorrencia.id.desc()),
        execution_options={INCLUIR_EXCLUIDOS: com_ocultas}).scalars().all()


def da_foto(nome):
    """A ocorrência dona desta foto (oculta ou não), ou None se a foto é de outra coisa."""
    return db.session.execute(
        db.select(Ocorrencia).where(Ocorrencia.foto == nome),
        execution_options={INCLUIR_EXCLUIDOS: True}).scalars().first()


# --- Ajudantes -------------------------------------------------------------------------

def _limpar(texto):
    """Quebra de linha conta como um caractere; o PostgreSQL não aceita o caractere nulo."""
    return (texto or "").replace("\r\n", "\n").replace("\x00", "").strip()


def _periferico(equipamento, periferico_id):
    """(id ou None, é válido?). Vazio vale: o periférico é opcional."""
    if periferico_id in (None, ""):
        return None, True
    ativos = db.session.execute(
        db.select(Periferico.id).where(Periferico.equipamento_id == equipamento.id)).scalars()
    for ativo in ativos:
        if str(ativo) == str(periferico_id):
            return ativo, True
    return None, False
