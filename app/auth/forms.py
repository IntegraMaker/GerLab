"""Formulários do blueprint auth (o Flask-WTF já inclui o token CSRF)."""
from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, RadioField, StringField
from wtforms.validators import DataRequired, Length


class FormularioEntrar(FlaskForm):
    email = EmailField(
        "E-mail institucional",
        validators=[DataRequired("Informe o e-mail."), Length(max=254)],
    )
    senha = PasswordField(
        "Senha",
        validators=[DataRequired("Informe a senha.")],
    )


class FormularioConfirmar(FlaskForm):
    """Senha do cadastro, pedida na página do link (ALT-002)."""
    senha = PasswordField("Senha", validators=[DataRequired("Informe a senha.")])


class FormularioCadastro(FlaskForm):
    """Só recebe os dados: as regras ficam em app/services/cadastro.py.

    Não existe campo de perfil: se alguém enviar um, ele é ignorado (RF-002).
    """
    dominio = RadioField(
        "1. Quem é você?",
        choices={"academico.ifpb.edu.br": "Estudante", "ifpb.edu.br": "Servidor"},
        default="ifpb.edu.br",
        validate_choice=False,   # quem confere é o serviço
    )
    nome = StringField("2. Nome completo")
    prefixo = StringField("3. E-mail institucional")
    senha = PasswordField("4. Senha")
    confirmacao = PasswordField("Confirmar senha")
    solicitar_admin = BooleanField("Solicitar perfil de Administrador")


class FormularioEsqueci(FlaskForm):
    """Tela "Esqueci minha senha" (UC04): só o e-mail, igual ao do login."""
    email = EmailField(
        "E-mail institucional",
        validators=[DataRequired("Informe o e-mail."), Length(max=254)],
    )


class FormularioRedefinir(FlaskForm):
    """Senha nova, digitada duas vezes. As regras ficam em app/services/recuperacao.py."""
    senha = PasswordField("Nova senha")
    confirmacao = PasswordField("Confirmar nova senha")


class FormularioAlterarSenha(FlaskForm):
    """"Minha conta" (RF-027): senha atual e a nova duas vezes. Regras em app/services/minha_conta.py."""
    senha_atual = PasswordField("Senha atual")
    senha = PasswordField("Nova senha")
    confirmacao = PasswordField("Confirmar nova senha")
