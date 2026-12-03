"""Pedido de perfil Administrador feito em "Minha conta" (SPEC-02 RF-003, UC20 FA1; Issue #12).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez.
Quem pode pedir (só Servidor) é conferido na rota, pelo @exige (403).
"""
from sqlalchemy.exc import IntegrityError

from app.domain.erros import ConflitoDeEstado
from app.extensions import db
from app.models import EstadoSolicitacaoAdmin, Perfil, SolicitacaoAdmin, Usuario
from app.services.notificacoes import notificar

EM_ABERTO = (EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO, EstadoSolicitacaoAdmin.PENDENTE)


def ultimo_pedido(usuario):
    """O pedido mais recente da pessoa (para a tela mostrar o estado), ou None."""
    return db.session.execute(
        db.select(SolicitacaoAdmin).filter_by(usuario_id=usuario.id)
        .order_by(SolicitacaoAdmin.id.desc()).limit(1)
    ).scalar_one_or_none()


def solicitar_admin(usuario):
    """Cria o pedido já PENDENTE e avisa os Administradores.

    Já existe um pedido em aberto → ConflitoDeEstado (409), sem mudar nada.
    Depois de um pedido RECUSADO, pode pedir de novo (decisão da Issue #12).
    """
    em_aberto = db.session.execute(
        db.select(SolicitacaoAdmin.id).where(
            SolicitacaoAdmin.usuario_id == usuario.id,
            SolicitacaoAdmin.estado.in_(EM_ABERTO),
        )
    ).first()
    if em_aberto is not None:
        raise ConflitoDeEstado("Já existe um pedido de Administrador em aberto.")

    pedido = SolicitacaoAdmin(usuario=usuario, estado=EstadoSolicitacaoAdmin.PENDENTE)
    try:
        # Dois cliques ao mesmo tempo: o índice único do banco barra o segundo.
        with db.session.begin_nested():
            db.session.add(pedido)
    except IntegrityError:
        raise ConflitoDeEstado("Já existe um pedido de Administrador em aberto.") from None

    avisar_administradores(usuario)
    return pedido


def avisar_administradores(usuario):
    """Notifica todos os Administradores ativos de que `usuario` pediu o perfil."""
    administradores = db.session.execute(
        db.select(Usuario).filter_by(perfil=Perfil.ADMINISTRADOR, ativo=True)
    ).scalars().all()
    # Sem item para abrir por enquanto: a tela da fila ainda não existe (SPEC-09),
    # e um aviso com item sem tela apareceria como "item excluído".
    notificar(administradores, autor=usuario,
              texto=f"{usuario.nome} pediu o perfil de Administrador.")
