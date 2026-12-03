from urllib.parse import urlsplit

from flask import (
    current_app, flash, make_response, redirect, render_template, request, session, url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from app.auth import bp
from app.extensions import db
from app.auth.decoradores import exige
from app.auth.forms import (
    FormularioAlterarSenha, FormularioCadastro, FormularioConfirmar, FormularioEntrar,
    FormularioEsqueci, FormularioRedefinir,
)
from app.domain.permissoes import Acao
from app.models import TipoToken, Usuario
from app.services.autenticacao import ResultadoLogin, autenticar
from app.services.cadastro import ErroCadastro, cadastrar
from app.services.minha_conta import alterar_senha
from app.services.pedido_admin import solicitar_admin, ultimo_pedido
from app.services.confirmacao import (
    ResultadoConfirmacao, confirmar_conta, enviar_confirmacao, reenviar_por_link_expirado,
)
from app.services.recuperacao import (
    ResultadoRedefinicao, pedir_recuperacao, redefinir_senha,
)
from app.services.recuperacao import reenviar_por_link_expirado as reenviar_recuperacao_vencida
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


def _pagina_com_link_secreto(modelo, status, **contexto):
    resposta = make_response(render_template(modelo, **contexto), status)
    # O endereço contém o link secreto: não guardar a página nem contar o
    # endereço a outros sites. (same-origin: o CSRF em HTTPS precisa dele aqui.)
    resposta.headers["Cache-Control"] = "no-store"
    resposta.headers["Referrer-Policy"] = "same-origin"
    return resposta


def _pagina_confirmar(texto, status, formulario=None, situacao=None, erro=None):
    return _pagina_com_link_secreto(
        "auth/confirmar.html", status,
        texto=texto, formulario=formulario, situacao=situacao, erro=erro,
    )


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


# --- Recuperação de senha (SPEC-02 RF-004, UC04, ALT-003; Issue #11) ---

# A mesma frase exista ou não o e-mail (RF-004).
MSG_RECUPERACAO_PEDIDA = (
    "Se houver uma conta com este e-mail, enviamos um link para criar uma senha nova. "
    "Confira sua caixa de entrada."
)
MSG_LINK_RECUPERACAO_ENVIADO = "Enviamos um novo link para o seu e-mail institucional."


@bp.route("/esqueci-senha", methods=["GET", "POST"])
def esqueci_senha():
    """Pedir o link de recuperação (UC04). A resposta nunca revela se o e-mail existe."""
    if current_user.is_authenticated:
        return redirect(url_for("main.inicio"))

    formulario = FormularioEsqueci()
    if formulario.validate_on_submit():
        pedir_recuperacao(formulario.email.data)
        db.session.commit()   # link e e-mail: tudo ou nada
        flash(MSG_RECUPERACAO_PEDIDA, "success")
        return redirect(url_for("auth.entrar"))

    status = 400 if request.method == "POST" else 200
    return render_template("auth/esqueci_senha.html", formulario=formulario), status


def _pagina_recuperar(texto, status, formulario=None, situacao=None):
    return _pagina_com_link_secreto(
        "auth/recuperar.html", status, texto=texto, formulario=formulario, situacao=situacao,
    )


@bp.route("/recuperar/<texto>", methods=["GET", "POST"])
def recuperar(texto):
    """Criar a senha nova pelo link do e-mail. Abrir (GET) só mostra o formulário."""
    situacao, _ = conferir_token(texto, TipoToken.RECUPERACAO)
    if situacao.name != "VALIDO":
        return _pagina_recuperar(texto, 400, situacao=situacao.name)

    formulario = FormularioRedefinir()
    if not formulario.validate_on_submit():
        return _pagina_recuperar(texto, 400 if request.method == "POST" else 200, formulario)

    resultado, erros = redefinir_senha(texto, formulario.senha.data, formulario.confirmacao.data)
    # As senhas nunca voltam para a página.
    formulario.senha.data = formulario.confirmacao.data = None

    if resultado is ResultadoRedefinicao.OK:
        db.session.commit()   # senha, sessões, link e confirmação: tudo ou nada
        # Quem estava logado neste navegador também sai (as sessões caíram).
        logout_user()
        flash("Senha alterada! Entre com a senha nova.", "success")
        return redirect(url_for("auth.entrar"))

    db.session.rollback()   # nada mudou: solta a trava
    if resultado is ResultadoRedefinicao.SENHA_INVALIDA:
        for campo, mensagens in erros.items():
            formulario[campo].errors = mensagens
        return _pagina_recuperar(texto, 400, formulario)
    return _pagina_recuperar(texto, 400, situacao=resultado.name)


@bp.post("/recuperar/<texto>/reenviar")
def reenviar_recuperacao(texto):
    """Botão "Enviar outro" da página de link vencido: ninguém digita e-mail."""
    # Um segundo clique no mesmo link vencido cai aqui: ao criar o link novo,
    # o vencido foi marcado como trocado (e nenhum e-mail extra sai).
    if not reenviar_recuperacao_vencida(texto):
        db.session.rollback()
        return _pagina_recuperar(texto, 400, situacao="INVALIDO")
    db.session.commit()
    flash(MSG_LINK_RECUPERACAO_ENVIADO, "success")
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


# --- Minha conta (SPEC-02 RF-003, RF-027, UC20; Issue #12) -----------------------

def _pagina_minha_conta(formulario=None, status=200):
    return render_template(
        "auth/minha_conta.html",
        formulario=formulario or FormularioAlterarSenha(),
        pedido=ultimo_pedido(current_user),
    ), status


@bp.get("/minha-conta")
@exige(Acao.GERENCIAR_PROPRIA_CONTA)
def minha_conta():
    """Só mostra os dados (decisão da Issue #12: nada é editado aqui além da senha)."""
    return _pagina_minha_conta()


@bp.post("/minha-conta/senha")
@exige(Acao.GERENCIAR_PROPRIA_CONTA)
def minha_conta_senha():
    formulario = FormularioAlterarSenha()
    if not formulario.validate_on_submit():
        return _pagina_minha_conta(formulario, 400)

    usuario = current_user._get_current_object()
    erros = alterar_senha(usuario, formulario.senha_atual.data,
                          formulario.senha.data, formulario.confirmacao.data)
    # As senhas nunca voltam para a página.
    formulario.senha_atual.data = formulario.senha.data = formulario.confirmacao.data = None

    if erros:
        db.session.rollback()   # nada mudou
        for campo, mensagens in erros.items():
            formulario[campo].errors = mensagens
        return _pagina_minha_conta(formulario, 400)

    db.session.commit()   # senha nova e sessões encerradas: tudo ou nada
    # As sessões caíram (versão + 1). Esta aqui ganha uma pulseira nova, com o
    # número atual, e continua valendo; as dos outros aparelhos não.
    login_user(usuario)
    flash("Senha alterada! Você continua aqui, mas saiu dos outros aparelhos.", "success")
    return redirect(url_for("auth.minha_conta"))


@bp.post("/minha-conta/solicitar-admin")
@exige(Acao.SOLICITAR_ADMINISTRADOR)   # Estudante (e Administrador) → 403
def minha_conta_solicitar_admin():
    # Pedido em aberto → ConflitoDeEstado → 409 (app/erros.py), nada muda.
    solicitar_admin(current_user._get_current_object())
    db.session.commit()
    flash("Pedido enviado! Os Administradores foram avisados. "
          "Até a decisão, você continua como Servidor.", "success")
    return redirect(url_for("auth.minha_conta"))
