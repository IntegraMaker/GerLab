"""Testes da Issue #9 (P-009), Etapa 1: pedido de Administrador no cadastro."""
import pytest
from sqlalchemy.exc import IntegrityError

from app.models import EstadoSolicitacaoAdmin, Perfil, SolicitacaoAdmin, Usuario
from app.services.cadastro import cadastrar

SENHA = "Segredo123"


def _cadastrar(dominio="ifpb.edu.br", pedir=True):
    cadastrar(nome="João Lima", prefixo="joao.lima", dominio=dominio,
              senha=SENHA, confirmacao=SENHA, solicitar_admin=pedir)


def _pedidos(banco):
    return banco.session.execute(banco.select(SolicitacaoAdmin)).scalars().all()


def _usuarios(banco):
    return banco.session.execute(banco.select(Usuario)).scalars().all()


def test_servidor_pede_admin_e_o_pedido_fica_em_espera(banco):
    _cadastrar()
    banco.session.commit()

    (usuario,) = _usuarios(banco)
    (pedido,) = _pedidos(banco)
    assert pedido.usuario == usuario
    assert pedido.estado is EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO
    assert usuario.perfil is Perfil.SERVIDOR   # até a decisão, segue Servidor


def test_servidor_que_nao_pede_nao_tem_pedido(banco):
    _cadastrar(pedir=False)
    banco.session.commit()
    assert len(_usuarios(banco)) == 1 and _pedidos(banco) == []


def test_estudante_marcando_a_caixa_nao_cria_pedido(banco):
    _cadastrar(dominio="academico.ifpb.edu.br")
    banco.session.commit()

    (usuario,) = _usuarios(banco)   # a conta é criada normalmente
    assert usuario.perfil is Perfil.ESTUDANTE
    assert _pedidos(banco) == []


@pytest.mark.parametrize("confirmado", [True, False])
def test_email_ja_existente_nao_ganha_pedido(banco, confirmado):
    dono = Usuario(nome="Dona", email="joao.lima@ifpb.edu.br", perfil=Perfil.SERVIDOR,
                   ativo=True, confirmado=confirmado)
    dono.definir_senha("OutraSenha9")
    banco.session.add(dono)
    banco.session.commit()

    _cadastrar()
    banco.session.commit()
    assert _pedidos(banco) == []


def test_banco_recusa_dois_pedidos_em_aberto_da_mesma_pessoa(banco):
    _cadastrar()
    banco.session.commit()
    (usuario,) = _usuarios(banco)

    banco.session.add(SolicitacaoAdmin(usuario=usuario,
                                       estado=EstadoSolicitacaoAdmin.PENDENTE))
    with pytest.raises(IntegrityError):
        banco.session.commit()
    banco.session.rollback()


def test_pedido_decidido_nao_impede_um_novo(banco):
    _cadastrar()
    (pedido,) = _pedidos(banco)
    pedido.estado = EstadoSolicitacaoAdmin.RECUSADA
    banco.session.flush()

    banco.session.add(SolicitacaoAdmin(usuario=pedido.usuario,
                                       estado=EstadoSolicitacaoAdmin.PENDENTE))
    banco.session.commit()
    assert len(_pedidos(banco)) == 2
