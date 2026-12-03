"""Recuperação de senha (SPEC-02 RF-004, UC04, ALT-003; Issue #11).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez.
`agora` só é passado nos testes ("relógio simulado").
"""
import enum

from flask import current_app

from app.domain.senha import problemas_da_senha
from app.extensions import db
from app.models import EstadoSolicitacaoAdmin, SolicitacaoAdmin, TipoToken, Usuario
from app.services.emails import enfileirar_email
from app.services.tokens import (
    SituacaoToken, conferir_token, criar_token, gastar_token, pode_enviar,
)


class ResultadoRedefinicao(enum.Enum):
    OK = "OK"
    SENHA_INVALIDA = "SENHA_INVALIDA"   # fora da política ou diferentes: o link continua valendo
    EXPIRADO = "EXPIRADO"               # a tela oferece "Enviar outro"
    INVALIDO = "INVALIDO"               # não existe, já usado, trocado ou conta desativada


_DA_SITUACAO = {
    SituacaoToken.EXPIRADO: ResultadoRedefinicao.EXPIRADO,
    SituacaoToken.INVALIDO: ResultadoRedefinicao.INVALIDO,
}


def _criar_link(usuario, agora):
    """Cria o link de recuperação. None se a conta está desativada ou se faz menos de 1 minuto."""
    if not usuario.ativo:
        return None
    if not pode_enviar(usuario, TipoToken.RECUPERACAO, agora=agora):
        return None
    texto = criar_token(usuario, TipoToken.RECUPERACAO, agora=agora)
    # O endereço vem do config, nunca do cabeçalho enviado pelo navegador.
    return f"{current_app.config['APP_URL'].rstrip('/')}/recuperar/{texto}"


def _validade():
    horas = current_app.config["TOKEN_RECUPERACAO_HORAS"]
    return "1 hora" if horas == 1 else f"{horas} horas"


def enviar_recuperacao(usuario, agora=None):
    """Cria um link novo e enfileira o e-mail. False se nada foi enviado."""
    link = _criar_link(usuario, agora)
    if link is None:
        return False
    enfileirar_email(
        usuario.email,
        "GERLab: redefinir sua senha",
        f"Olá, {usuario.nome}!\n\n"
        "Recebemos um pedido para redefinir a senha da sua conta no GERLab. "
        "Para criar uma senha nova, abra o link:\n\n"
        f"{link}\n\n"
        f"O link vale por {_validade()} e só pode ser usado uma vez.\n\n"
        "Se não foi você, ignore esta mensagem: sua senha continua a mesma.\n",
    )
    return True


def pedir_recuperacao(email, agora=None):
    """Tela "Esqueci minha senha". Devolve sempre None: a tela não muda.

    E-mail inexistente, conta desativada ou pedido repetido em menos de
    1 minuto: nenhum e-mail sai, e quem pediu não percebe diferença.
    """
    email = (email or "").strip().lower()
    usuario = db.session.execute(
        db.select(Usuario).filter_by(email=email)
    ).scalar_one_or_none()
    if usuario is not None:
        enviar_recuperacao(usuario, agora=agora)


def enviar_aviso_de_tentativa(usuario, agora=None):
    """Cadastro com e-mail de conta já confirmada (RF-001): aviso com link de recuperação.

    Em menos de 1 minuto do último link, não envia nada (como na confirmação).
    """
    link = _criar_link(usuario, agora)
    if link is None:
        return False
    enfileirar_email(
        usuario.email,
        "GERLab: tentativa de cadastro com seu e-mail",
        f"Olá, {usuario.nome}!\n\n"
        "Alguém tentou criar uma conta no GERLab com este e-mail, mas você já "
        "tem uma conta. Nada foi alterado.\n\n"
        "Se foi você e esqueceu a senha, crie uma nova por este link:\n\n"
        f"{link}\n\n"
        f"O link vale por {_validade()} e só pode ser usado uma vez.\n\n"
        "Se não foi você, ignore esta mensagem.\n",
    )
    return True


def reenviar_por_link_expirado(texto, agora=None):
    """Botão "Enviar outro" da página de link vencido. True se um e-mail foi enfileirado.

    O próprio link vencido diz qual é a conta: ninguém digita e-mail.
    """
    situacao, token = conferir_token(texto, TipoToken.RECUPERACAO, agora=agora)
    if situacao is not SituacaoToken.EXPIRADO:
        return False
    return enviar_recuperacao(token.usuario, agora=agora)


def redefinir_senha(texto, senha, confirmacao, agora=None):
    """Troca a senha se o link vale. Devolve (ResultadoRedefinicao, erros).

    `erros` é {campo: [mensagens]} quando a senha nova é recusada.
    Ao trocar: todas as sessões caem e o link é gasto. Conta não confirmada
    fica confirmada, e o pedido de Administrador em espera é apagado (ALT-003).
    """
    situacao, token = conferir_token(texto, TipoToken.RECUPERACAO, agora=agora)
    if situacao is not SituacaoToken.VALIDO:
        return _DA_SITUACAO[situacao], {}

    # Mesma ordem da confirmação: trava a pessoa e confere o link de novo.
    # Com dois envios ao mesmo tempo, o segundo encontra o link já gasto.
    usuario = token.usuario
    db.session.refresh(usuario, with_for_update=True)
    situacao, token = conferir_token(texto, TipoToken.RECUPERACAO, agora=agora, travar=True)
    if situacao is not SituacaoToken.VALIDO:
        return _DA_SITUACAO[situacao], {}
    if not usuario.ativo:
        return ResultadoRedefinicao.INVALIDO, {}

    erros = validar_nova_senha(usuario, senha or "", confirmacao or "")
    if erros:
        return ResultadoRedefinicao.SENHA_INVALIDA, erros

    usuario.definir_senha(senha)
    usuario.encerrar_sessoes()
    gastar_token(token, agora=agora)
    if not usuario.confirmado:
        usuario.confirmado = True
        _apagar_pedido_em_espera(usuario)
    return ResultadoRedefinicao.OK, {}


def validar_nova_senha(usuario, senha, confirmacao):
    """Nova senha na política e digitada igual duas vezes. {} = tudo certo (usado também na #12)."""
    erros = {}
    prefixo = usuario.email.split("@")[0]
    problemas = problemas_da_senha(senha, prefixo, current_app.config["SENHA_MIN_CARACTERES"])
    if problemas:
        erros["senha"] = problemas
    if senha != confirmacao:
        erros["confirmacao"] = ["As duas senhas precisam ser iguais."]
    return erros


def _apagar_pedido_em_espera(usuario):
    """ALT-003: o pedido feito no cadastro (talvez por um impostor) não entra na fila."""
    db.session.execute(
        db.delete(SolicitacaoAdmin).where(
            SolicitacaoAdmin.usuario_id == usuario.id,
            SolicitacaoAdmin.estado == EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO,
        )
    )
