"""Confirmação de conta e reenvio do link (SPEC-02 RF-003/RF-004, UC02, ALT-002; Issue #10).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez.
`agora` só é passado nos testes ("relógio simulado").
"""
import enum

from flask import current_app

from app.extensions import db
from app.models import EstadoSolicitacaoAdmin, Perfil, SolicitacaoAdmin, TipoToken, Usuario
from app.services.emails import enfileirar_email
from app.services.limite_login import esta_bloqueado, registrar_tentativa
from app.services.notificacoes import notificar
from app.services.tokens import (
    SituacaoToken, conferir_token, criar_token, gastar_token, pode_enviar,
)


class ResultadoConfirmacao(enum.Enum):
    OK = "OK"
    SENHA_ERRADA = "SENHA_ERRADA"   # o link continua valendo
    BLOQUEADO = "BLOQUEADO"         # muitos erros de senha (RNF-004)
    EXPIRADO = "EXPIRADO"           # UC02 FE1: a tela oferece reenviar
    INVALIDO = "INVALIDO"           # UC02 FE2


_DA_SITUACAO = {
    SituacaoToken.EXPIRADO: ResultadoConfirmacao.EXPIRADO,
    SituacaoToken.INVALIDO: ResultadoConfirmacao.INVALIDO,
}


def _pode_ser_confirmada(usuario):
    return usuario.ativo and not usuario.confirmado


def enviar_confirmacao(usuario, agora=None):
    """Cria um link novo e enfileira o e-mail. False se nada foi enviado.

    Nada é enviado se a conta não pode ser confirmada (já confirmada ou
    desativada) ou se o último link tem menos de 1 minuto.
    """
    db.session.flush()   # um usuário recém-criado ainda não tem id
    if not _pode_ser_confirmada(usuario):
        return False
    if not pode_enviar(usuario, TipoToken.CONFIRMACAO, agora=agora):
        return False

    texto = criar_token(usuario, TipoToken.CONFIRMACAO, agora=agora)
    # O endereço vem do config, nunca do cabeçalho enviado pelo navegador.
    link = f"{current_app.config['APP_URL'].rstrip('/')}/confirmar/{texto}"
    horas = current_app.config["TOKEN_CONFIRMACAO_HORAS"]
    enfileirar_email(
        usuario.email,
        "GERLab: confirme sua conta",
        f"Olá, {usuario.nome}!\n\n"
        "Recebemos um cadastro no GERLab com este e-mail. Para confirmar a "
        "conta, abra o link e digite a senha que você criou no cadastro:\n\n"
        f"{link}\n\n"
        f"O link vale por {horas} horas e só pode ser usado uma vez.\n\n"
        "Se não foi você, ignore esta mensagem.\n",
    )
    return True


def reenviar_por_link_expirado(texto, agora=None):
    """Reenvio pedido na página de link vencido. True se um e-mail foi enfileirado.

    O próprio link vencido diz qual é a conta: ninguém digita e-mail.
    """
    situacao, token = conferir_token(texto, TipoToken.CONFIRMACAO, agora=agora)
    if situacao is not SituacaoToken.EXPIRADO:
        return False
    return enviar_confirmacao(token.usuario, agora=agora)


def confirmar_conta(texto, senha, ip, agora=None):
    """Confirma a conta se o link vale E a senha é a do cadastro (ALT-002)."""
    situacao, token = conferir_token(texto, TipoToken.CONFIRMACAO, agora=agora)
    if situacao is not SituacaoToken.VALIDO:
        return _DA_SITUACAO[situacao]

    # Trava a pessoa e só então confere o link de novo: com dois envios ao
    # mesmo tempo, o segundo espera e encontra o link já gasto. A ordem é a
    # mesma de criar_token (pessoa, depois token), para um não travar o outro.
    usuario = token.usuario
    db.session.refresh(usuario, with_for_update=True)
    situacao, token = conferir_token(texto, TipoToken.CONFIRMACAO, agora=agora, travar=True)
    if situacao is not SituacaoToken.VALIDO:
        return _DA_SITUACAO[situacao]
    if not _pode_ser_confirmada(usuario):
        return ResultadoConfirmacao.INVALIDO

    # Senha errada aqui conta no mesmo bloqueio do login.
    if esta_bloqueado(usuario.email, ip, agora=agora):
        return ResultadoConfirmacao.BLOQUEADO
    if not usuario.verificar_senha(senha or ""):
        registrar_tentativa(usuario.email, ip, sucesso=False, agora=agora)
        return ResultadoConfirmacao.SENHA_ERRADA

    usuario.confirmado = True
    gastar_token(token, agora=agora)
    _ativar_pedido_de_admin(usuario)
    return ResultadoConfirmacao.OK


def _ativar_pedido_de_admin(usuario):
    """RF-003: o pedido feito no cadastro entra na fila e os Administradores são avisados."""
    pedido = db.session.execute(
        db.select(SolicitacaoAdmin).filter_by(
            usuario_id=usuario.id, estado=EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO)
    ).scalar_one_or_none()
    if pedido is None:
        return
    pedido.estado = EstadoSolicitacaoAdmin.PENDENTE

    administradores = db.session.execute(
        db.select(Usuario).filter_by(perfil=Perfil.ADMINISTRADOR, ativo=True)
    ).scalars().all()
    # Sem item para abrir por enquanto: a tela da fila ainda não existe, e um
    # aviso com item sem tela apareceria como "item excluído".
    notificar(administradores, autor=usuario,
              texto=f"{usuario.nome} pediu o perfil de Administrador.")
