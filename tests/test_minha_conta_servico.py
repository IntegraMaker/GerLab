"""Testes da Issue #12 (P-012), Etapa 1: alterar senha e pedir Administrador em "Minha conta"."""
import pytest

from app.domain.erros import ConflitoDeEstado
from app.models import EstadoSolicitacaoAdmin, Notificacao, Perfil, SolicitacaoAdmin, Usuario
from app.services.minha_conta import alterar_senha
from app.services.pedido_admin import solicitar_admin, ultimo_pedido

SENHA, NOVA = "Segredo123", "Novinha456"


def _pessoa(banco, email, perfil=Perfil.SERVIDOR, ativo=True):
    usuario = Usuario(nome=email.split("@")[0], email=email, perfil=perfil,
                      ativo=ativo, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


@pytest.fixture
def ana(banco):
    return _pessoa(banco, "ana@ifpb.edu.br")


def _pedidos(banco):
    return banco.session.execute(
        banco.select(SolicitacaoAdmin).order_by(SolicitacaoAdmin.id)).scalars().all()


def _avisos(banco, usuario):
    return banco.session.execute(
        banco.select(Notificacao).filter_by(destinatario_id=usuario.id)).scalars().all()


# --- Alterar a senha (RF-027) ---------------------------------------------------

def test_senha_atual_errada_nada_muda(banco, ana):
    versao = ana.sessao_versao
    erros = alterar_senha(ana, "Errada999", NOVA, NOVA)
    banco.session.commit()

    assert erros == {"senha_atual": ["A senha atual está incorreta."]}
    assert ana.verificar_senha(SENHA) and not ana.verificar_senha(NOVA)
    assert ana.sessao_versao == versao


@pytest.mark.parametrize("atual", ["", None])
def test_senha_atual_vazia_conta_como_errada(banco, ana, atual):
    assert "senha_atual" in alterar_senha(ana, atual, NOVA, NOVA)
    assert ana.verificar_senha(SENHA)


def test_troca_valida_grava_a_nova_e_derruba_as_sessoes(banco, ana):
    versao = ana.sessao_versao
    erros = alterar_senha(ana, SENHA, NOVA, NOVA)
    banco.session.commit()

    assert erros == {}
    assert ana.verificar_senha(NOVA) and not ana.verificar_senha(SENHA)
    assert ana.sessao_versao == versao + 1


@pytest.mark.parametrize("nova, confirmacao, campo", [
    ("curta1", "curta1", "senha"),                 # menos de 8 caracteres
    ("semnumero", "semnumero", "senha"),           # sem número
    ("ana", "ana", "senha"),                       # igual ao prefixo do e-mail
    (NOVA, "Diferente789", "confirmacao"),         # digitada diferente
])
def test_nova_senha_fora_da_politica_nada_muda(banco, ana, nova, confirmacao, campo):
    versao = ana.sessao_versao
    erros = alterar_senha(ana, SENHA, nova, confirmacao)
    banco.session.commit()

    assert campo in erros
    assert ana.verificar_senha(SENHA)
    assert ana.sessao_versao == versao


# --- Pedido de Administrador (RF-003) -------------------------------------------

def test_servidor_pede_admin_fica_pendente_e_avisa_os_administradores(banco, ana):
    adm1 = _pessoa(banco, "adm1@ifpb.edu.br", Perfil.ADMINISTRADOR)
    adm2 = _pessoa(banco, "adm2@ifpb.edu.br", Perfil.ADMINISTRADOR)
    inativo = _pessoa(banco, "adm3@ifpb.edu.br", Perfil.ADMINISTRADOR, ativo=False)

    solicitar_admin(ana)
    banco.session.commit()

    (pedido,) = _pedidos(banco)
    assert pedido.usuario == ana and pedido.estado is EstadoSolicitacaoAdmin.PENDENTE
    assert ana.perfil is Perfil.SERVIDOR   # até a decisão, segue Servidor
    for adm in (adm1, adm2):
        (aviso,) = _avisos(banco, adm)
        assert "ana pediu o perfil de Administrador" in aviso.texto
    assert _avisos(banco, inativo) == []
    assert _avisos(banco, ana) == []       # o autor não recebe aviso


@pytest.mark.parametrize("estado", [EstadoSolicitacaoAdmin.PENDENTE,
                                    EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO])
def test_segundo_pedido_em_aberto_da_409_e_nada_muda(banco, ana, estado):
    adm = _pessoa(banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)
    banco.session.add(SolicitacaoAdmin(usuario=ana, estado=estado))
    banco.session.commit()

    with pytest.raises(ConflitoDeEstado):
        solicitar_admin(ana)
    banco.session.commit()

    assert len(_pedidos(banco)) == 1
    assert _avisos(banco, adm) == []


def test_depois_de_recusado_pode_pedir_de_novo(banco, ana):
    banco.session.add(SolicitacaoAdmin(usuario=ana, estado=EstadoSolicitacaoAdmin.RECUSADA,
                                       justificativa="Ainda não."))
    banco.session.commit()

    solicitar_admin(ana)
    banco.session.commit()

    assert [p.estado for p in _pedidos(banco)] == [EstadoSolicitacaoAdmin.RECUSADA,
                                                    EstadoSolicitacaoAdmin.PENDENTE]
    assert ultimo_pedido(ana).estado is EstadoSolicitacaoAdmin.PENDENTE


def test_ultimo_pedido_de_quem_nunca_pediu_e_none(banco, ana):
    assert ultimo_pedido(ana) is None
