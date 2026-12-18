"""Formulários do Administrador. As regras ficam em app/services/ (o formulário só leva os dados)."""
from flask_wtf import FlaskForm
from wtforms import BooleanField, FileField, RadioField, SelectField, StringField, TextAreaField

from app.domain.icones import ICONES

TIPOS = [("EQUIPAMENTO", "Equipamento"), ("PERIFERICO", "Periférico")]


class FormularioCategoria(FlaskForm):
    nome = StringField("Nome")
    # validate_choice=False: quem confere tipo e ícone é o serviço (mensagens em português).
    tipo = RadioField("Tipo", choices=TIPOS, validate_choice=False)
    icone = RadioField("Ícone", choices=list(ICONES.items()), validate_choice=False)


class FormularioSala(FlaskForm):
    nome = StringField("Nome")
    bloco = StringField("Bloco")
    # Texto, e não número: o serviço aceita vírgula ou ponto e explica o erro em português.
    largura = StringField("Largura (m)")
    comprimento = StringField("Comprimento (m)")
    observacoes = TextAreaField("Observações (opcional)")


class FormularioEquipamento(FlaskForm):
    nome = StringField("Nome")
    # As opções (categorias do tipo equipamento) são preenchidas na rota.
    categoria = SelectField("Categoria", validate_choice=False)
    descricao = TextAreaField("Descrição (opcional)")
    localizacao = StringField("Localização / bancada (opcional)")
    observacoes = TextAreaField("Observações (opcional)")
    foto = FileField("Foto (opcional)")
    remover_foto = BooleanField("Remover a foto atual")


class FormularioPeriferico(FlaskForm):
    nome = StringField("Nome")
    # As opções (categorias do tipo periférico) são preenchidas na rota.
    categoria = SelectField("Categoria", validate_choice=False)


class FormularioConfirmacao(FlaskForm):
    """Só leva o token CSRF: usado nas telas "Excluir?"."""
