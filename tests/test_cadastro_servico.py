"""Testes da Issue #9 (P-009), Etapa 1: regras do cadastro (sem tela)."""
import inspect

import pytest

from app.models import EmailPendente, Perfil, Usuario
from app.services import cadastro
from app.services.cadastro import MSG_SO_PREFIXO, ErroCadastro, cadastrar

SENHA = "Segredo123"


def _cadastrar(**mudancas):
    dados = dict(nome="João Lima", prefixo="joao.lima", dominio="ifpb.edu.br",
                 senha=SENHA, confirmacao=SENHA)
    dados.update(mudancas)
    return cadastrar(**dados)


def _usuarios(banco):
    return banco.session.execute(banco.select(Usuario)).scalars().all()


def _emails(banco):
    return banco.session.execute(banco.select(EmailPendente)).scalars().all()


def _existente(banco, confirmado):
    usuario = Usuario(nome="Dona da Conta", email="joao.lima@ifpb.edu.br",
                      perfil=Perfil.SERVIDOR, ativo=True, confirmado=confirmado)
    usuario.definir_senha("OutraSenha9")
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


@pytest.mark.parametrize("dominio, perfil", [
    ("academico.ifpb.edu.br", Perfil.ESTUDANTE),
    ("ifpb.edu.br", Perfil.SERVIDOR),
])
def test_dominio_define_o_perfil(banco, dominio, perfil):
    _cadastrar(dominio=dominio)
    banco.session.commit()

    (usuario,) = _usuarios(banco)
    assert usuario.email == f"joao.lima@{dominio}"
    assert usuario.perfil is perfil


def test_cadastro_nao_aceita_parametro_de_perfil():
    assert "perfil" not in inspect.signature(cadastrar).parameters


def test_conta_nasce_nao_confirmada_com_hash_e_um_email(banco):
    _cadastrar()
    banco.session.commit()

    (usuario,) = _usuarios(banco)
    assert usuario.confirmado is False
    assert usuario.ativo is True
    assert usuario.senha_hash != SENHA
    assert usuario.verificar_senha(SENHA)
    (email,) = _emails(banco)
    assert email.destinatario == "joao.lima@ifpb.edu.br"
    assert "confirme" in email.assunto


@pytest.mark.parametrize("prefixo", ["joao@ifpb.edu.br", "joao@", "@", "", "   "])
def test_prefixo_com_arroba_ou_vazio_e_recusado(banco, prefixo):
    with pytest.raises(ErroCadastro) as erro:
        _cadastrar(prefixo=prefixo)
    assert erro.value.erros["prefixo"] == [MSG_SO_PREFIXO]
    assert _usuarios(banco) == [] and _emails(banco) == []


@pytest.mark.parametrize("prefixo", ["joão", "joao lima", "a" * 65, "joao\nbcc"])
def test_prefixo_com_formato_invalido_e_recusado(banco, prefixo):
    with pytest.raises(ErroCadastro) as erro:
        _cadastrar(prefixo=prefixo)
    assert "prefixo" in erro.value.erros
    assert _usuarios(banco) == []


@pytest.mark.parametrize("mudanca, campo", [
    ({"nome": "  "}, "nome"),
    ({"nome": "x" * 151}, "nome"),
    ({"dominio": "gmail.com"}, "dominio"),
    ({"dominio": None}, "dominio"),
    ({"senha": "abcdefgh", "confirmacao": "abcdefgh"}, "senha"),
    ({"confirmacao": "Segredo124"}, "confirmacao"),
])
def test_outros_campos_invalidos(banco, mudanca, campo):
    with pytest.raises(ErroCadastro) as erro:
        _cadastrar(**mudanca)
    assert list(erro.value.erros) == [campo]
    assert _usuarios(banco) == []


def test_email_confirmado_nao_cria_conta_e_avisa_o_dono(banco):
    dono = _existente(banco, confirmado=True)

    assert _cadastrar(nome="Impostor", prefixo="JOAO.LIMA") is None
    banco.session.commit()

    (usuario,) = _usuarios(banco)
    assert usuario.nome == "Dona da Conta"
    assert usuario.verificar_senha("OutraSenha9")   # a senha não mudou
    (email,) = _emails(banco)
    assert email.destinatario == dono.email
    assert "tentativa" in email.assunto


def test_email_nao_confirmado_recebe_a_confirmacao_de_novo(banco):
    _existente(banco, confirmado=False)

    _cadastrar(nome="Impostor")
    banco.session.commit()

    (usuario,) = _usuarios(banco)
    assert usuario.nome == "Dona da Conta"
    assert usuario.verificar_senha("OutraSenha9")
    (email,) = _emails(banco)
    assert "confirme" in email.assunto


def test_dois_cadastros_ao_mesmo_tempo_nao_dao_erro(banco, monkeypatch):
    """A busca não acha o e-mail, mas outra pessoa o grava logo em seguida."""
    _existente(banco, confirmado=True)
    busca_real = cadastro._buscar
    respostas = iter([lambda email: None, busca_real])
    monkeypatch.setattr(cadastro, "_buscar", lambda email: next(respostas)(email))

    _cadastrar()
    banco.session.commit()

    assert len(_usuarios(banco)) == 1
    (email,) = _emails(banco)
    assert "tentativa" in email.assunto


def test_cadastrar_nao_faz_commit(banco):
    _cadastrar()
    banco.session.rollback()
    assert _usuarios(banco) == [] and _emails(banco) == []
