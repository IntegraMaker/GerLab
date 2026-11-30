"""Cadastro por domínio (SPEC-02 RF-001 a RF-003, UC01; Issue #9).

A pessoa escolhe o domínio e digita só a parte antes do @. O perfil vem do
domínio: ninguém consegue escolher o próprio perfil, porque a função nem tem
um parâmetro para isso.
"""
import re

from flask import current_app
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app.domain.senha import problemas_da_senha
from app.extensions import db
from app.models import EstadoSolicitacaoAdmin, Perfil, SolicitacaoAdmin, Usuario
from app.services.emails import enfileirar_email

# RF-002: o domínio decide o perfil.
PERFIL_POR_DOMINIO = {
    "academico.ifpb.edu.br": Perfil.ESTUDANTE,
    "ifpb.edu.br": Perfil.SERVIDOR,
}

NOME_MAX = 150
PREFIXO_MAX = 64
_PREFIXO_VALIDO = re.compile(r"[a-z0-9._-]+")

MSG_SO_PREFIXO = "Informe só a parte antes do @."


class ErroCadastro(ValueError):
    """Dados inválidos. `erros` é um dicionário {campo: [mensagens]}."""

    def __init__(self, erros):
        super().__init__("Cadastro inválido.")
        self.erros = erros


def cadastrar(nome, prefixo, dominio, senha, confirmacao, solicitar_admin=False):
    """Cria a conta não confirmada e enfileira o e-mail (sem commit).

    Se o e-mail já existe, não cria nada e avisa o dono por e-mail. Quem chama
    não recebe diferença nenhuma (devolve sempre None), para a tela não revelar
    quais e-mails estão cadastrados. Dados inválidos → ErroCadastro.
    """
    nome = (nome or "").strip()
    prefixo = (prefixo or "").strip().lower()
    senha = senha or ""

    erros = _validar(nome, prefixo, dominio, senha, confirmacao or "")
    if erros:
        raise ErroCadastro(erros)

    email = f"{prefixo}@{dominio}"

    # O hash é demorado de propósito. Calculá-lo sempre, até para e-mail já
    # cadastrado, evita que o tempo de resposta denuncie quem tem conta.
    senha_hash = generate_password_hash(senha)

    existente = _buscar(email)
    if existente is None:
        usuario = Usuario(nome=nome, email=email, senha_hash=senha_hash,
                          perfil=PERFIL_POR_DOMINIO[dominio],
                          ativo=True, confirmado=False)
        try:
            # Savepoint: se outra pessoa gravou o mesmo e-mail neste exato
            # instante, só a criação é desfeita, e tratamos como já existente.
            with db.session.begin_nested():
                db.session.add(usuario)
        except IntegrityError:
            existente = _buscar(email)
            if existente is None:
                raise   # o erro não foi de e-mail repetido
        else:
            if solicitar_admin and usuario.perfil is Perfil.SERVIDOR:
                # RF-003: em espera; entra na fila quando a conta for confirmada (#10).
                # Estudante que forçar a caixa é ignorado: a conta nasce sem pedido.
                db.session.add(SolicitacaoAdmin(
                    usuario=usuario,
                    estado=EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO,
                ))
            _enfileirar_confirmacao(usuario)
            return

    if existente.confirmado:
        _enfileirar_aviso_de_tentativa(existente)
    else:
        _enfileirar_confirmacao(existente)


def _buscar(email):
    return db.session.execute(
        db.select(Usuario).filter_by(email=email)
    ).scalar_one_or_none()


def _validar(nome, prefixo, dominio, senha, confirmacao):
    erros = {}

    if not nome:
        erros["nome"] = ["Informe o nome completo."]
    elif len(nome) > NOME_MAX:
        erros["nome"] = [f"O nome deve ter no máximo {NOME_MAX} caracteres."]
    elif not nome.isprintable():
        erros["nome"] = ["O nome tem um caractere inválido."]

    if dominio not in PERFIL_POR_DOMINIO:
        erros["dominio"] = ["Escolha Estudante ou Servidor."]

    if not prefixo or "@" in prefixo:
        erros["prefixo"] = [MSG_SO_PREFIXO]
    elif len(prefixo) > PREFIXO_MAX or not _PREFIXO_VALIDO.fullmatch(prefixo):
        erros["prefixo"] = ["Use apenas letras sem acento, números, ponto, hífen ou sublinhado."]

    problemas = problemas_da_senha(senha, prefixo, current_app.config["SENHA_MIN_CARACTERES"])
    if problemas:
        erros["senha"] = problemas
    if senha != confirmacao:
        erros["confirmacao"] = ["As duas senhas precisam ser iguais."]

    return erros


# Os links destes e-mails chegam com os tokens: confirmação na Issue #10 e
# recuperação de senha na Issue #11.
def _enfileirar_confirmacao(usuario):
    enfileirar_email(
        usuario.email,
        "GERLab: confirme sua conta",
        f"Olá, {usuario.nome}!\n\n"
        "Recebemos um cadastro no GERLab com este e-mail. A conta ainda "
        "precisa ser confirmada.\n\n"
        "Se não foi você, ignore esta mensagem.\n",
    )


def _enfileirar_aviso_de_tentativa(usuario):
    enfileirar_email(
        usuario.email,
        "GERLab: tentativa de cadastro com seu e-mail",
        f"Olá, {usuario.nome}!\n\n"
        "Alguém tentou criar uma conta no GERLab com este e-mail, mas você já "
        "tem uma conta. Nada foi alterado.\n\n"
        "Se não foi você, ignore esta mensagem.\n",
    )
