"""Testes da Issue #10 (P-010), Etapa 3: telas de confirmação e reenvio."""
import re
from datetime import datetime, timedelta, timezone

import pytest

from app.models import (
    EmailPendente, EstadoSolicitacaoAdmin, Notificacao, Perfil, SolicitacaoAdmin, TipoToken, Usuario,
)
from app.services.tokens import criar_token
from tests.test_login import SENHA, _criar_usuario, _entrar, _logado

EMAIL = "maria2024@ifpb.edu.br"


@pytest.fixture
def cliente(app, banco):
    return app.test_client()


@pytest.fixture
def maria(banco):
    return _criar_usuario(banco, confirmado=False)


def _link(banco, usuario, horas_atras=0):
    agora = datetime.now(timezone.utc) - timedelta(hours=horas_atras)
    texto = criar_token(usuario, TipoToken.CONFIRMACAO, agora=agora)
    banco.session.commit()
    return f"/confirmar/{texto}"


def _csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


def _enviar(cliente, url, senha=SENHA):
    csrf = _csrf(cliente.get(url).get_data(as_text=True))
    return cliente.post(url, data={"senha": senha, "csrf_token": csrf})


def _emails(banco):
    return banco.session.execute(
        banco.select(EmailPendente).order_by(EmailPendente.id)).scalars().all()


def _confirmada(banco):
    banco.session.expire_all()
    return banco.session.execute(banco.select(Usuario.confirmado).filter_by(email=EMAIL)).scalar_one()


# --- Confirmar ---

def test_abrir_o_link_nao_confirma(cliente, banco, maria):
    resposta = cliente.get(_link(banco, maria))
    assert resposta.status_code == 200 and "Confirmar conta" in resposta.get_data(as_text=True)
    assert not _confirmada(banco)


def test_senha_certa_confirma_leva_ao_login_e_o_link_deixa_de_valer(cliente, banco, maria):
    url = _link(banco, maria)
    resposta = _enviar(cliente, url)
    assert resposta.status_code == 302 and resposta.headers["Location"] == "/entrar"
    assert "Conta confirmada" in cliente.get("/entrar").get_data(as_text=True)
    assert _confirmada(banco) and not _logado(cliente)

    de_novo = cliente.get(url)
    assert de_novo.status_code == 400 and "Link inválido" in de_novo.get_data(as_text=True)
    _entrar(cliente, EMAIL, SENHA)
    assert _logado(cliente)


@pytest.mark.parametrize("senha", ["Errada123", ""])
def test_senha_errada_nao_confirma_e_nao_volta_para_a_pagina(cliente, banco, maria, senha):
    url = _link(banco, maria)
    resposta = _enviar(cliente, url, senha)
    assert resposta.status_code == 400 and not _confirmada(banco)
    assert "Errada123" not in resposta.get_data(as_text=True)
    assert _enviar(cliente, url).status_code == 302   # o link continua valendo


def test_sexta_tentativa_e_bloqueada_mesmo_com_senha_certa(cliente, banco, maria):
    url = _link(banco, maria)
    for _ in range(5):
        _enviar(cliente, url, "Errada123")
    resposta = _enviar(cliente, url)
    assert resposta.status_code == 429
    assert "Aguarde 15 minutos" in resposta.get_data(as_text=True) and not _confirmada(banco)


def test_post_sem_csrf_nao_confirma(cliente, banco, maria):
    assert cliente.post(_link(banco, maria), data={"senha": SENHA}).status_code == 400
    assert not _confirmada(banco)


def test_link_desconhecido(cliente):
    resposta = cliente.get("/confirmar/nao-existe")
    assert resposta.status_code == 400 and "Link inválido" in resposta.get_data(as_text=True)


def test_pagina_do_link_nao_fica_guardada_nem_vaza_o_endereco(cliente, banco, maria):
    resposta = cliente.get(_link(banco, maria))
    assert resposta.headers["Cache-Control"] == "no-store"
    assert resposta.headers["Referrer-Policy"] == "same-origin"


def test_pedido_de_admin_vira_pendente_e_administrador_e_avisado(cliente, banco, maria):
    pedido = SolicitacaoAdmin(usuario=maria, estado=EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO)
    admin = Usuario(nome="Adm", email="adm@ifpb.edu.br", senha_hash="x", ativo=True,
                    perfil=Perfil.ADMINISTRADOR, confirmado=True)
    banco.session.add_all([pedido, admin])
    banco.session.commit()
    _enviar(cliente, _link(banco, maria))

    banco.session.expire_all()
    assert pedido.estado is EstadoSolicitacaoAdmin.PENDENTE
    aviso = banco.session.execute(banco.select(Notificacao)).scalar_one()
    assert aviso.destinatario_id == admin.id


# --- Link vencido ---

def test_link_de_25_horas_oferece_reenvio_que_funciona(cliente, banco, maria):
    url = _link(banco, maria, horas_atras=25)
    pagina = cliente.get(url)
    html = pagina.get_data(as_text=True)
    assert pagina.status_code == 400 and "Link vencido" in html and "Reenviar link" in html

    resposta = cliente.post(f"{url}/reenviar", data={"csrf_token": _csrf(html)})
    assert resposta.status_code == 302 and resposta.headers["Location"] == "/entrar"
    (email,) = _emails(banco)
    novo = re.search(r"/confirmar/\S+", email.corpo).group(0)
    assert _enviar(cliente, novo).status_code == 302 and _confirmada(banco)


def test_link_vencido_nao_confirma_por_post(cliente, banco, maria):
    url = _link(banco, maria, horas_atras=25)
    assert _enviar(cliente, url).status_code == 400 and not _confirmada(banco)


def test_link_ainda_valido_nao_pede_reenvio(cliente, banco, maria):
    url = _link(banco, maria)
    csrf = _csrf(cliente.get(url).get_data(as_text=True))
    assert cliente.post(f"{url}/reenviar", data={"csrf_token": csrf}).status_code == 400
    assert _emails(banco) == []


# --- Reenvio a partir do login ---

def _reenviar(cliente):
    csrf = _csrf(cliente.get("/entrar").get_data(as_text=True))
    return cliente.post("/reenviar-confirmacao", data={"csrf_token": csrf})


def test_login_de_conta_nao_confirmada_oferece_reenvio(cliente, banco, maria):
    html = _entrar(cliente, EMAIL, SENHA).get_data(as_text=True)
    assert "Reenviar link" in html
    assert _reenviar(cliente).status_code == 302
    assert len(_emails(banco)) == 1


def test_segundo_reenvio_em_menos_de_um_minuto_e_recusado(cliente, banco, maria):
    _entrar(cliente, EMAIL, SENHA)
    _reenviar(cliente)
    resposta = _reenviar(cliente)
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 429 and "Aguarde" in html and "Reenviar link" in html
    assert len(_emails(banco)) == 1


@pytest.mark.parametrize("email, senha", [(EMAIL, "Errada123"), ("ninguem@ifpb.edu.br", SENHA)])
def test_sem_senha_certa_nao_ha_reenvio(cliente, banco, maria, email, senha):
    assert "Reenviar link" not in _entrar(cliente, email, senha).get_data(as_text=True)
    assert _reenviar(cliente).status_code == 302
    assert _emails(banco) == []


def test_login_errado_depois_esquece_a_conta_anterior(cliente, banco, maria):
    _entrar(cliente, EMAIL, SENHA)
    _entrar(cliente, EMAIL, "Errada123")
    _reenviar(cliente)
    assert _emails(banco) == []


def test_conta_confirmada_nesse_meio_tempo_nao_recebe_link(cliente, banco, maria):
    _entrar(cliente, EMAIL, SENHA)
    maria.confirmado = True
    banco.session.commit()
    assert _reenviar(cliente).status_code == 302
    assert _emails(banco) == []


def test_reenvio_so_por_post_com_csrf(cliente, banco, maria):
    _entrar(cliente, EMAIL, SENHA)
    assert cliente.get("/reenviar-confirmacao").status_code == 405
    assert cliente.post("/reenviar-confirmacao").status_code == 400
    assert _emails(banco) == []
