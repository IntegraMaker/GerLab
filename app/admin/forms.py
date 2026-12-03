"""Formulários do Administrador. As regras ficam em app/services/ (o formulário só leva os dados)."""
from flask_wtf import FlaskForm
from wtforms import RadioField, StringField

from app.domain.icones import ICONES

TIPOS = [("EQUIPAMENTO", "Equipamento"), ("PERIFERICO", "Periférico")]


class FormularioCategoria(FlaskForm):
    nome = StringField("Nome")
    # validate_choice=False: quem confere tipo e ícone é o serviço (mensagens em português).
    tipo = RadioField("Tipo", choices=TIPOS, validate_choice=False)
    icone = RadioField("Ícone", choices=list(ICONES.items()), validate_choice=False)
