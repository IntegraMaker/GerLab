"""Configurações do GERLab, lidas de variáveis de ambiente (SPEC-01 §7)."""
import os
from datetime import timedelta


def _env_int(nome, padrao):
    return int(os.environ.get(nome, padrao))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # CSRF global (Flask-WTF). O HTMX envia o token no cabeçalho X-CSRFToken.
    WTF_CSRF_ENABLED = True
    WTF_CSRF_HEADERS = ["X-CSRFToken"]

    # Parâmetros da SPEC-01 §7 (alteráveis por variável de ambiente)
    TOKEN_CONFIRMACAO_HORAS = _env_int("TOKEN_CONFIRMACAO_HORAS", 24)
    TOKEN_RECUPERACAO_HORAS = _env_int("TOKEN_RECUPERACAO_HORAS", 1)
    REENVIO_LINK_SEGUNDOS = _env_int("REENVIO_LINK_SEGUNDOS", 60)
    SENHA_MIN_CARACTERES = _env_int("SENHA_MIN_CARACTERES", 8)
    LOGIN_MAX_FALHAS = _env_int("LOGIN_MAX_FALHAS", 5)
    LOGIN_JANELA_MINUTOS = _env_int("LOGIN_JANELA_MINUTOS", 15)
    LOGIN_BLOQUEIO_MINUTOS = _env_int("LOGIN_BLOQUEIO_MINUTOS", 15)
    SESSAO_EXPIRA_HORAS = _env_int("SESSAO_EXPIRA_HORAS", 2)
    SALA_DIMENSAO_MAX_M = _env_int("SALA_DIMENSAO_MAX_M", 100)
    SALA_MAX_EQUIPAMENTOS = _env_int("SALA_MAX_EQUIPAMENTOS", 200)
    OCORRENCIA_MAX_CARACTERES = _env_int("OCORRENCIA_MAX_CARACTERES", 2000)
    OBSERVACAO_MAX_CARACTERES = _env_int("OBSERVACAO_MAX_CARACTERES", 5000)
    PARECER_MIN_CARACTERES = _env_int("PARECER_MIN_CARACTERES", 10)
    IMAGEM_MAX_MB = _env_int("IMAGEM_MAX_MB", 5)
    IMAGEM_FORMATOS = ("jpg", "jpeg", "png")
    # Pasta das imagens enviadas (RF-012): fora de app/static, servida só pela
    # rota /imagens/<nome>, que exige login. No Docker é o volume "imagens".
    IMAGEM_DIR = os.environ.get("IMAGEM_DIR", "/srv/gerlab/imagens")
    # Limite do pedido inteiro: a foto (IMAGEM_MAX_MB) + uma folga para os campos
    # de texto do formulário. Acima disso o Flask responde 413 sozinho.
    MAX_CONTENT_LENGTH = IMAGEM_MAX_MB * 1024 * 1024 + 256 * 1024
    # Telas com foto (app/limites.py) aceitam pedidos maiores, para que a foto acima
    # de IMAGEM_MAX_MB volte ao formulário com o texto mantido (decisão da Issue #16).
    FORM_COM_FOTO_MAX_MB = 20
    PRIORIDADES = ("Baixa", "Média", "Alta")

    # Endereço do site usado nos links dos e-mails (Issue #10).
    APP_URL = os.environ.get("APP_URL", "http://localhost:5000")

    # E-mails (SPEC-08 RF-021). "log" só escreve no log (desenvolvimento e
    # testes); "smtp" envia de verdade pelo Gmail do projeto (produção).
    EMAIL_TRANSPORTE = os.environ.get("EMAIL_TRANSPORTE", "log")
    EMAIL_MAX_TENTATIVAS = _env_int("EMAIL_MAX_TENTATIVAS", 3)
    EMAIL_INTERVALO_SEGUNDOS = _env_int("EMAIL_INTERVALO_SEGUNDOS", 10)
    EMAIL_REMETENTE = os.environ.get("EMAIL_REMETENTE", "")
    SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORTA = _env_int("SMTP_PORTA", 587)
    SMTP_USUARIO = os.environ.get("SMTP_USUARIO", "")
    SMTP_SENHA = os.environ.get("SMTP_SENHA", "")      # senha de app: só no .env
    SMTP_TIMEOUT_SEGUNDOS = _env_int("SMTP_TIMEOUT_SEGUNDOS", 20)

    # Sessão (SPEC-02 RNF-004): expira após SESSAO_EXPIRA_HORAS sem atividade.
    # A cada requisição o prazo recomeça (SESSION_REFRESH_EACH_REQUEST).
    PERMANENT_SESSION_LIFETIME = timedelta(hours=SESSAO_EXPIRA_HORAS)
    SESSION_REFRESH_EACH_REQUEST = True
    SESSION_COOKIE_HTTPONLY = True      # o JavaScript da página não lê o cookie
    SESSION_COOKIE_SAMESITE = "Lax"     # outro site não envia o cookie em POST
    SESSION_COOKIE_SECURE = False       # True em produção (cookie só via HTTPS)


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = os.environ.get("SECRET_KEY", "chave-apenas-para-testes")
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL")
    EMAIL_TRANSPORTE = "log"   # testes nunca enviam e-mail de verdade


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True


config_por_nome = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
