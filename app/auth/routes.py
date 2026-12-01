from urllib.parse import urlsplit

from flask import (
    current_app, flash, make_response, redirect, render_template, request, session, url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from app.auth import bp
from app.extensions import db
from app.auth.forms import FormularioCadastro, FormularioConfirmar, FormularioEntrar
from app.models import TipoToken, Usuario
from app.services.autenticacao import ResultadoLogin, autenticar
from app.services.cadastro import ErroCadastro, cadastrar
from app.services.confirmacao import (
    ResultadoConfirmacao, confirmar_conta, enviar_confirmacao, reenviar_por_link_expirado,
)
from app.services.tokens import conferir_token

MENSAGENS = {
    # FE1: a mesma frase para e-mail inexistente e para senha errada.
    ResultadoLogin.CREDENCIAIS_INVALIDAS:
        "E-mail ou senha inválidos. Confira os dados e tente de novo.",
    # FE2: a tela mostra também o botão "Reenviar link" (Issue #10).
    ResultadoLogin.NAO_CONFIRMADA:
        "Sua conta ainda não foi confirmada. Abra o link de confirmação "
        "que enviamos para o seu e-mail institucional.",
    # FE3
    ResultadoLogin.DESATIVADA:
        "Sua conta está desativada. Procure a coordenação do curso.",
    # FE4 (Issue #5): genérica — não diz se o motivo é o e-mail ou o IP,
    # nem se a conta existe. O tempo vem do config (LOGIN_BLOQUEIO_MINUTOS).
    ResultadoLogin.BLOQUEADO:
        "Muitas tentativas de entrar. Aguarde {minutos} minutos e tente de novo.",
}


# Guarda na sessão (cookie assinado) qual conta pode pedir o reenvio: só quem
# acabou de acertar a senha de uma conta não confirmada. Ninguém digita e-mail.
CHAVE_REENVIO = "reenvio_usuario_id"

MSG_LINK_ENVIADO = "Enviamos um novo link de confirmação para o seu e-mail institucional."


def _destino_seguro(proximo):
    """Só aceita voltar para uma página do próprio GERLab.

    Impede o golpe do "redirecionamento aberto": um link como
    /entrar?next=https://site-falso.com levaria a pessoa, logo depois
    de entrar, para fora do sistema.
    """
    if not proximo or not proximo.startswith("/") or proximo.startswith("//"):
        return None
    partes = urlsplit(proximo)
    if partes.scheme or partes.netloc:
        return None
    return proximo


@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if current_user.is_authenticated:
        return redirect(url_for("main.inicio"))

    formulario = FormularioEntrar()
    erro = None
    oferecer_reenvio = False

    if formulario.validate_on_submit():
        resultado, usuario = autenticar(
            formulario.email.data, formulario.senha.data, ip=request.remote_addr
        )
        db.session.commit()   # grava a anotação no caderno da portaria
        session.pop(CHAVE_REENVIO, None)
        if resultado is ResultadoLogin.OK:
            login_user(usuario)
            session.permanent = True   # passa a valer o prazo de 2 h sem atividade
            destino = _destino_seguro(request.args.get("next"))
            return redirect(destino or url_for("main.inicio"))
        erro = MENSAGENS[resultado].format(
            minutos=current_app.config["LOGIN_BLOQUEIO_MINUTOS"]
        )
        if resultado is ResultadoLogin.NAO_CONFIRMADA:
            session[CHAVE_REENVIO] = usuario.id
            oferecer_reenvio = True

    formulario.senha.data = None   # a senha nunca volta para a página
    return render_template("auth/entrar.html", formulario=formulario, erro=erro,
                           oferecer_reenvio=oferecer_reenvio)


@bp.post("/reenviar-confirmacao")
def reenviar_confirmacao():
    """Reenvio oferecido no login de conta não confirmada (UC03 FE2)."""
    usuario_id = session.get(CHAVE_REENVIO)
    usuario = db.session.get(Usuario, usuario_id) if usuario_id else None
    if usuario is None or usuario.confirmado or not usuario.ativo:
        session.pop(CHAVE_REENVIO, None)
        flash("Entre com seu e-mail e senha para continuar.", "info")
        return redirect(url_for("auth.entrar"))

    if enviar_confirmacao(usuario):
        db.session.commit()   # link e e-mail: tudo ou nada
        flash(MSG_LINK_ENVIADO, "success")
        return redirect(url_for("auth.entrar"))

    # RF-004: no máximo 1 reenvio por minuto.
    db.session.rollback()   # solta a trava
    segundos = current_app.config["REENVIO_LINK_SEGUNDOS"]
    return render_template(
        "auth/entrar.html", formulario=FormularioEntrar(formdata=None), oferecer_reenvio=True,
        erro=f"Aguarde {segundos} segundos entre um envio e outro.",
    ), 429


def _pagina_confirmar(texto, status, formulario=None, situacao=None, erro=None):
    resposta = make_response(render_template(
        "auth/confirmar.html", texto=texto, formulario=formulario, situacao=situacao, erro=erro,
    ), status)
    # O endereço contém o link secreto: não guardar a página nem contar o
    # endereço a outros sites. (same-origin: o CSRF em HTTPS precisa dele aqui.)
    resposta.headers["Cache-Control"] = "no-store"
    resposta.headers["Referrer-Policy"] = "same-origin"
    return resposta


@bp.route("/confirmar/<texto>", methods=["GET", "POST"])
def confirmar(texto):
    """Confirmação de conta (SPEC-02 RF-004, UC02, ALT-002). Abrir (GET) não confirma."""
    situacao, _ = conferir_token(texto, TipoToken.CONFIRMACAO)
    if situacao.name != "VALIDO":
        return _pagina_confirmar(texto, 400, situacao=situacao.name)

    formulario = FormularioConfirmar()
    if not formulario.validate_on_submit():
        return _pagina_confirmar(texto, 400 if request.method == "POST" else 200, formulario)

    resultado = confirmar_conta(texto, formulario.senha.data, ip=request.remote_addr)
    db.session.commit()   # confirmação, pedido e avisos (ou a falha anotada): tudo ou nada
    formulario.senha.data = None   # a senha nunca volta para a página

    if resultado is ResultadoConfirmacao.OK:
        flash("Conta confirmada! Agora é só entrar.", "success")
        return redirect(url_for("auth.entrar"))
    if resultado is ResultadoConfirmacao.SENHA_ERRADA:
        return _pagina_confirmar(
            texto, 400, formulario, erro="Senha incorreta. Confira e tente de novo.")
    if resultado is ResultadoConfirmacao.BLOQUEADO:
        minutos = current_app.config["LOGIN_BLOQUEIO_MINUTOS"]
        return _pagina_confirmar(
            texto, 429, formulario,
            erro=f"Muitas tentativas. Aguarde {minutos} minutos e tente de novo.")
    return _pagina_confirmar(texto, 400, situacao=resultado.name)


@bp.post("/confirmar/<texto>/reenviar")
def reenviar_link_expirado(texto):
    """Reenvio oferecido na página de link vencido (UC02 FE1)."""
    if not reenviar_por_link_expirado(texto):
        db.session.rollback()
        return _pagina_confirmar(texto, 400, situacao="INVALIDO")
    db.session.commit()
    flash(MSG_LINK_ENVIADO, "success")
    return redirect(url_for("auth.entrar"))


# A mesma frase para e-mail novo e para e-mail já cadastrado (RF-001).
MSG_CADASTRO_RECEBIDO = (
    "Cadastro recebido! Enviamos uma mensagem para o seu e-mail institucional."
)


@bp.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    """Criar conta (SPEC-02 RF-001 a RF-003, UC01)."""
    if current_user.is_authenticated:
        return redirect(url_for("main.inicio"))

    formulario = FormularioCadastro()
    status = 200

    if formulario.validate_on_submit():
        try:
            cadastrar(
                formulario.nome.data, formulario.prefixo.data, formulario.dominio.data,
                formulario.senha.data, formulario.confirmacao.data,
                solicitar_admin=formulario.solicitar_admin.data,
            )
        except ErroCadastro as erro:
            for campo, mensagens in erro.erros.items():
                formulario[campo].errors = mensagens
            status = 400
        else:
            db.session.commit()   # conta, pedido e e-mail: tudo ou nada
            flash(MSG_CADASTRO_RECEBIDO, "success")
            return redirect(url_for("auth.entrar"))

    # As senhas nunca voltam para a página.
    formulario.senha.data = formulario.confirmacao.data = None
    return render_template("auth/cadastro.html", formulario=formulario), status


@bp.post("/sair")
@login_required
def sair():
    """Encerra a sessão (SPEC-02 RF-026, UC20 FA2).

    Decisão aprovada pelo estudante (Issue #4): sair aperta o "botão de
    emergência" (sessao_versao + 1). Assim a sessão é invalidada no
    servidor: mesmo uma cópia do cookie deixa de valer. Efeito colateral
    aceito: a pessoa também sai dos outros aparelhos.

    É POST (com token CSRF), e não um link GET, para que outro site não
    consiga deslogar alguém só por incluir uma imagem apontando para /sair.
    """
    current_user.encerrar_sessoes()
    db.session.commit()
    logout_user()
    flash("Você saiu do GERLab.", "success")
    return redirect(url_for("auth.entrar"))
